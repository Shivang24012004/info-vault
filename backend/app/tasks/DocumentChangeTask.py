import logging
import os
import uuid

from opensearchpy.helpers import bulk
from transformers import AutoTokenizer

from docling.document_converter import DocumentConverter
from docling_core.transforms.chunker.doc_chunk import DocChunk
from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
from docling_core.transforms.chunker.tokenizer.huggingface import (
    HuggingFaceTokenizer,
)

from app.core.database import SessionLocal
from app.core.opensearch import client as opensearch_client
from app.helpers.document_download import download_document_file
from app.helpers.opensearch_acl import document_access_uris
from app.repositories.DocumentRepository import DocumentRepository
from app.repositories.JobsRepository import JobsRepository
from app.repositories.UserPermissionRepository import UserPermissionRepository
from app.services.EmbeddingService import EmbeddingService
from app.types.Document import OpenSearchDocumentChunk

logger = logging.getLogger(__name__)

INDEX = "document_chunks"
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))

# Tokenizer for HybridChunker; keep aligned with the dedicated embedding family.
CHUNK_TOKENIZER_MODEL = os.getenv(
    "CHUNK_TOKENIZER_MODEL", "Qwen/Qwen3-Embedding-0.6B"
)
MAX_TOKENS = 5000

_hf_tokenizer = AutoTokenizer.from_pretrained(CHUNK_TOKENIZER_MODEL)
_chunk_tokenizer = HuggingFaceTokenizer(
    tokenizer=_hf_tokenizer,
    max_tokens=MAX_TOKENS,
)


def document_change_task(
    tenant_id: uuid.UUID | str,
    job_id: uuid.UUID | str,
    document_id: uuid.UUID | str,
) -> None:
    """
    Re-extract a document after a checksum change:
    1. Download the file from source_uri
    2. Convert and chunk via Docling HybridChunker
    3. Embed chunks and upsert them into OpenSearch
    """
    tenant_id = uuid.UUID(str(tenant_id))
    job_id = uuid.UUID(str(job_id))
    document_id = uuid.UUID(str(document_id))

    db = SessionLocal()
    jobs = JobsRepository(db)
    documents = DocumentRepository(db)
    user_permissions = UserPermissionRepository(db)
    embeddings = EmbeddingService()

    downloaded_path: str | None = None
    should_cleanup_download = False

    try:
        job = jobs.get_by_id(job_id)
        if job is None or job.tenant_id != tenant_id:
            logger.warning(
                "Skipping document_change job %s: job missing or tenant mismatch",
                job_id,
            )
            return

        _set_job_status(jobs, job, "PROCESSING")

        document = documents.get_by_id(tenant_id, document_id)
        if document is None:
            _fail_job(jobs, job, "Document not found")
            return

        downloaded_path = download_document_file(document.source_uri)
        should_cleanup_download = downloaded_path != document.source_uri

        _delete_existing_chunks(document_id)

        allowed_user_ids = user_permissions.list_users_with_permission_uris(
            tenant_id=tenant_id,
            permission_uris=document_access_uris(tenant_id, document_id),
        )
        created_chunks = _extract_chunks(
            file_path=downloaded_path,
            tenant_id=tenant_id,
            document_id=document_id,
            allowed_user_ids=allowed_user_ids,
        )

        if created_chunks:
            _embed_chunks(embeddings, created_chunks)
            _upsert_chunks_to_opensearch(created_chunks)

        job.status = "COMPLETED"
        job.additional_data = {
            **(job.additional_data or {}),
            "checksum": document.checksum,
            "chunk_count": len(created_chunks),
        }
        jobs.update(job)
    except Exception as error:
        logger.exception(
            "document_change_task failed for document %s job %s",
            document_id,
            job_id,
        )
        try:
            job = jobs.get_by_id(job_id)
            if job is not None:
                _fail_job(jobs, job, str(error))
        except Exception:
            logger.exception("Failed to mark job %s as FAILED", job_id)
        finally:
            _cleanup_download(downloaded_path, should_cleanup_download)
    finally:
        _cleanup_download(downloaded_path, should_cleanup_download)
        db.close()


def _extract_chunks(
    file_path: str,
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    allowed_user_ids: list[str],
) -> list[OpenSearchDocumentChunk]:
    converter = DocumentConverter()
    result = converter.convert(file_path)
    chunker = HybridChunker(
        tokenizer=_chunk_tokenizer,
        merge_peers=True,
        repeat_table_header=True,
        always_emit_headings=True,
    )

    created_chunks: list[OpenSearchDocumentChunk] = []
    for chunk in chunker.chunk(result.document):
        if not isinstance(chunk, DocChunk):
            continue

        content = chunker.contextualize(chunk)
        if not content.strip():
            continue

        pages = sorted(
            {
                provenance.page_no
                for item in chunk.meta.doc_items
                for provenance in item.prov
            }
        )
        created_chunks.append(
            OpenSearchDocumentChunk(
                chunk_id=str(uuid.uuid4()),
                document_id=str(document_id),
                tenant_id=str(tenant_id),
                page_number=pages[0] if pages else 1,
                allowed_user_ids=allowed_user_ids,
                text=content,
                embedding=None,
            )
        )
    return created_chunks


def _embed_chunks(
    embeddings: EmbeddingService,
    chunks: list[OpenSearchDocumentChunk],
) -> None:
    for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
        batch = chunks[start : start + EMBEDDING_BATCH_SIZE]
        vectors = embeddings.embed_texts([chunk.text for chunk in batch])
        for chunk, vector in zip(batch, vectors):
            chunk.embedding = vector


def _delete_existing_chunks(document_id: uuid.UUID) -> None:
    opensearch_client.delete_by_query(
        index=INDEX,
        body={"query": {"term": {"document_id": str(document_id)}}},
        refresh=True,
    )


def _upsert_chunks_to_opensearch(chunks: list[OpenSearchDocumentChunk]) -> int:
    """Index chunks by chunk_id (create or replace). Returns number of docs sent."""
    actions = [
        {
            "_op_type": "index",
            "_index": INDEX,
            "_id": chunk.chunk_id,
            "_source": chunk.model_dump(mode="json"),
        }
        for chunk in chunks
        if chunk.chunk_id and chunk.embedding
    ]
    if not actions:
        return 0

    success, errors = bulk(
        opensearch_client,
        actions,
        refresh=True,
        raise_on_error=False,
    )
    if errors:
        raise RuntimeError(f"OpenSearch bulk upsert failed: {errors[:3]}")
    return success


def _set_job_status(jobs: JobsRepository, job, status: str) -> None:
    job.status = status
    jobs.update(job)


def _fail_job(jobs: JobsRepository, job, error: str) -> None:
    job.status = "FAILED"
    job.additional_data = {
        **(job.additional_data or {}),
        "error": error,
    }
    jobs.update(job)


def _cleanup_download(path: str | None, should_cleanup: bool) -> None:
    if not should_cleanup or not path or not os.path.exists(path):
        return
    try:
        os.unlink(path)
    except OSError:
        logger.warning("Failed to remove temp file %s", path)
