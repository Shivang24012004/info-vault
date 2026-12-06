import logging
import os
import uuid

from opensearchpy.helpers import bulk

from app.core.database import SessionLocal
from app.core.opensearch import client as opensearch_client
from app.helpers.document_download import download_document_file
from app.repositories.DocumentRepository import DocumentRepository
from app.repositories.JobsRepository import JobsRepository
from app.services.EmbeddingService import EmbeddingService
from app.types.Document import OpenSearchDocumentChunk
from docling.document_converter import DocumentConverter
from docling_core.transforms.chunker.doc_chunk import DocChunk
from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
from docling_core.transforms.chunker.tokenizer.huggingface import (
    HuggingFaceTokenizer
)
from app.helpers.opensearch_acl import document_access_uris
from app.repositories.UserPermissionRepository import UserPermissionRepository
from transformers import AutoTokenizer

logger = logging.getLogger(__name__)

INDEX = "document_chunks"
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))
# Tokenizer for HybridChunker; keep aligned with the dedicated embedding family.
CHUNK_TOKENIZER_MODEL = os.getenv(
    "CHUNK_TOKENIZER_MODEL", "Qwen/Qwen3-Embedding-0.6B"
)
MAX_TOKENS = 5000

hf_tokenizer = AutoTokenizer.from_pretrained(CHUNK_TOKENIZER_MODEL)
tokenizer = HuggingFaceTokenizer(
    tokenizer=hf_tokenizer,
    max_tokens=MAX_TOKENS
)


def _upsert_chunks_to_opensearch(chunks: list[OpenSearchDocumentChunk]) -> int:
    """Index chunks by chunk_id (create or replace). Returns number of docs sent."""
    actions = []
    for chunk in chunks:
        if not chunk.chunk_id or not chunk.embedding:
            continue
        actions.append(
            {
                "_op_type": "index",
                "_index": INDEX,
                "_id": chunk.chunk_id,
                "_source": chunk.model_dump(mode="json"),
            }
        )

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
    embeddings = EmbeddingService()
    downloaded_path: str | None = None
    should_cleanup_download = False
    converter = DocumentConverter()
    user_permission_repository = UserPermissionRepository(db)

    try:
        job = jobs.get_by_id(job_id)
        if job is None or job.tenant_id != tenant_id:
            logger.warning(
                "Skipping document_change job %s: job missing or tenant mismatch",
                job_id,
            )
            return

        job.status = "PROCESSING"
        jobs.update(job)

        document = documents.get_by_id(tenant_id, document_id)
        if document is None:
            job.status = "FAILED"
            job.additional_data = {
                **(job.additional_data or {}),
                "error": "Document not found",
            }
            jobs.update(job)
            return

        downloaded_path = download_document_file(document.source_uri)
        should_cleanup_download = downloaded_path != document.source_uri

        # chunks.soft_delete_by_document(tenant_id, document_id)
        opensearch_client.delete_by_query(
            index=INDEX,
            body={"query": {"term": {"document_id": str(document_id)}}},
            refresh=True,
        )

        created_chunks: list[OpenSearchDocumentChunk] = []
        allowed_user_ids = user_permission_repository.list_users_with_permission_uris(
            tenant_id=tenant_id,
            permission_uris=document_access_uris(tenant_id, document_id),
        )

        result = converter.convert(downloaded_path)
        doc = result.document
        chunker = HybridChunker(
            tokenizer=tokenizer,
            merge_peers=True,
            repeat_table_header=True,
            always_emit_headings=True
        )

        for chunk in chunker.chunk(doc):
            if not isinstance(chunk, DocChunk):
                continue

            content = chunker.contextualize(chunk)
            if not content.strip():
                continue

            pages = sorted({
                provenance.page_no
                for item in chunk.meta.doc_items
                for provenance in item.prov
            })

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

        if created_chunks:
            for start in range(0, len(created_chunks), EMBEDDING_BATCH_SIZE):
                batch = created_chunks[start : start + EMBEDDING_BATCH_SIZE]
                vectors = embeddings.embed_texts([chunk.text for chunk in batch])
                for chunk, vector in zip(batch, vectors):
                    chunk.embedding = vector

            indexed = _upsert_chunks_to_opensearch(created_chunks)
            # logger.info(
            #     "Upserted %s/%s chunks to OpenSearch for document %s",
            #     indexed,
            #     len(created_chunks),
            #     document_id,
            # )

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
                job.status = "FAILED"
                job.additional_data = {
                    **(job.additional_data or {}),
                    "error": str(error),
                }
                jobs.update(job)
        except Exception:
            logger.exception("Failed to mark job %s as FAILED", job_id)
    finally:
        if should_cleanup_download and downloaded_path and os.path.exists(downloaded_path):
            try:
                os.unlink(downloaded_path)
            except OSError:
                logger.warning("Failed to remove temp file %s", downloaded_path)
        db.close()
