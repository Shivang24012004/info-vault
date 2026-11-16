import logging
import os
import uuid

from app.core.database import SessionLocal
from app.helpers.chunking import PARTS_PER_PAGE, split_into_equal_parts
from app.helpers.document_download import download_document_file
from app.models.DocumentChunk import DocumentChunk
from app.repositories.DocumentChunkRepository import DocumentChunkRepository
from app.repositories.DocumentRepository import DocumentRepository
from app.repositories.JobsRepository import JobsRepository
from app.services.EmbeddingService import EmbeddingService
from app.services.ExtractionService import extract_document

logger = logging.getLogger(__name__)

EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))


def document_change_task(
    tenant_id: uuid.UUID | str,
    job_id: uuid.UUID | str,
    document_id: uuid.UUID | str,
) -> None:
    """
    Re-extract a document after a checksum change:
    1. Download the file from source_uri
    2. Extract page markdown via datalab-indra
    3. Split each page into 4 equal chunks and persist them
    4. Embed each chunk via llama-server and store embeddings
    """
    tenant_id = uuid.UUID(str(tenant_id))
    job_id = uuid.UUID(str(job_id))
    document_id = uuid.UUID(str(document_id))

    db = SessionLocal()
    jobs = JobsRepository(db)
    documents = DocumentRepository(db)
    chunks = DocumentChunkRepository(db)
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

        chunks.soft_delete_by_document(tenant_id, document_id)

        created_chunks: list[DocumentChunk] = []
        for page in extract_document(downloaded_path):
            page_number = int(page["page_number"])
            page_text = page.get("text") or ""
            parts = split_into_equal_parts(page_text, PARTS_PER_PAGE)

            for part_text in parts:
                if not part_text.strip():
                    continue
                created_chunks.append(
                    DocumentChunk(
                        tenant_id=tenant_id,
                        document_id=document_id,
                        page_number=page_number,
                        text=part_text,
                        parent_chunk_id=None,
                        bounding_box=None,
                        embedding=None,
                    )
                )

        if created_chunks:
            created_chunks = chunks.create_many(created_chunks)

            for start in range(0, len(created_chunks), EMBEDDING_BATCH_SIZE):
                batch = created_chunks[start : start + EMBEDDING_BATCH_SIZE]
                vectors = embeddings.embed_texts([chunk.text for chunk in batch])
                for chunk, vector in zip(batch, vectors):
                    chunk.embedding = vector
                db.commit()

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
