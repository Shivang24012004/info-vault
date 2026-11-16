import uuid

from fastapi import BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.types.Document import DocumentResponse
from app.models.User import User
import logging
from app.core.cloudinary import (
    SignedUploadUrl,
    create_signed_upload_url as generate_signed_upload_url,
)
from app.models.Document import Document
from app.models.DocumentChunk import DocumentChunk
from app.models.Jobs import Jobs
from app.models.UserPermission import UserPermission
from app.repositories.DocumentChunkRepository import DocumentChunkRepository
from app.repositories.DocumentRepository import DocumentRepository
from app.repositories.JobsRepository import JobsRepository
from app.repositories.TenantRepository import TenantRepository
from app.repositories.UserPermissionRepository import UserPermissionRepository
from app.tasks.DocumentChangeTask import document_change_task
from app.services.ChatService import ChatService, ConversationNotFoundError
from app.services.EmbeddingService import EmbeddingService
import asyncio
import json

logger = logging.getLogger(__name__)

TOP_CHUNK_LIMIT = 8
PER_QUERY_LIMIT = 5
MAX_HISTORY_CHARS = 800
MAX_CONTEXT_CHARS = 6000

class TenantNotFoundError(Exception):
    pass


class DuplicateDocumentError(Exception):
    pass


class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = DocumentRepository(db)
        self.jobs = JobsRepository(db)
        self.tenants = TenantRepository(db)
        self.user_permissions = UserPermissionRepository(db)

    def create_signed_url(self, resource_type: str = "auto") -> SignedUploadUrl:
        return generate_signed_upload_url(resource_type=resource_type)

    def create_document(
        self,
        tenant_id: uuid.UUID,
        name: str,
        source_type: str,
        source_uri: str,
        size: int,
        checksum: str,
        background_tasks: BackgroundTasks,
        owner_user_id: uuid.UUID | None = None,
    ) -> Document:
        self._require_tenant(tenant_id)
        document = Document(
            tenant_id=tenant_id,
            name=name.strip(),
            source_type=source_type.strip(),
            source_uri=source_uri.strip(),
            size=size,
            checksum=checksum.strip(),
        )
        try:
            document = self.repository.create(document)

            if not self.repository.checksum_exist(tenant_id, document.checksum):
                job = self.jobs.create(
                    Jobs(
                        tenant_id=tenant_id,
                        job_type="document_change",
                        resource_type="document",
                        resource_id=document.id,
                        status="QUEUED",
                        additional_data={
                            "checksum": document.checksum,
                        },
                    )
                )
                
                
                background_tasks.add_task(
                    document_change_task,
                    tenant_id=tenant_id,
                    job_id=job.id,
                    document_id=document.id,
                )
                
            
        except IntegrityError as exc:
            self.db.rollback()
            raise DuplicateDocumentError from exc

        if owner_user_id is not None:
            write_uri = f"/{tenant_id}/documents/{document.id}/*"
            existing = self.user_permissions.get_by_user_and_uri(
                tenant_id,
                owner_user_id,
                write_uri,
            )
            if existing is None:
                self.user_permissions.create(
                    UserPermission(
                        user_id=owner_user_id,
                        tenant_id=tenant_id,
                        permission_uri=write_uri,
                    )
                )
        return document

    def get_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> Document | None:
        return self.repository.get_by_id(tenant_id, document_id)

    def list_documents(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[DocumentResponse]:
        self._require_tenant(tenant_id)
        documents = self.repository.list_accessible_for_user(
            tenant_id=tenant_id,
            user_id=user_id,
            skip=skip,
            limit=limit,
        )
        
        documentResponses = [
            DocumentResponse.model_validate(document)
            for document in documents
        ]
        
        return documentResponses

    def update_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
        background_tasks: BackgroundTasks,
        name: str | None = None,
        source_type: str | None = None,
        source_uri: str | None = None,
        size: int | None = None,
        checksum: str | None = None,
    ):
        document = self.repository.get_by_id(tenant_id, document_id)
        if document is None:
            return None

        old_checksum = document.checksum

        updates = {
            "name": name,
            "source_type": source_type,
            "source_uri": source_uri,
            "size": size,
            "checksum": checksum,
        }
        for field, value in updates.items():
            if value is not None:
                setattr(
                    document,
                    field,
                    value.strip() if isinstance(value, str) else value,
                )

        try:
            document = self.repository.update(document)
        except IntegrityError as exc:
            self.db.rollback()
            raise DuplicateDocumentError from exc

        if old_checksum != document.checksum:
            job = self.jobs.create(
                Jobs(
                    tenant_id=tenant_id,
                    job_type="document_change",
                    resource_type="document",
                    resource_id=document.id,
                    status="QUEUED",
                    additional_data={
                        "old_checksum": old_checksum,
                        "checksum": document.checksum,
                    },
                )
            )
            background_tasks.add_task(
                document_change_task,
                tenant_id=tenant_id,
                job_id=job.id,
                document_id=document.id,
            )

        return document
    
    async def chat_response(
        self,
        tenant_id: uuid.UUID,
        query: str,
        conversation_id: uuid.UUID,
        current_user: User,
    ):
        embedding_service = EmbeddingService()
        chunk_repo = DocumentChunkRepository(self.db)
        chat_service = ChatService(self.db)

        async def emit(payload: dict):
            yield_value = json.dumps(payload, default=str) + "\n"
            return yield_value

        # Load prior turn before saving the current user message.
        try:
            prior_chat = await asyncio.to_thread(
                chat_service.get_latest_chat,
                tenant_id,
                current_user.id,
                conversation_id,
            )
            await asyncio.to_thread(
                chat_service.create_chat,
                tenant_id,
                current_user.id,
                conversation_id,
                query,
                "user",
            )
        except ConversationNotFoundError:
            yield await emit(
                {
                    "type": "error",
                    "content": "Conversation not found",
                }
            )
            yield await emit({"type": "done"})
            return

        # 0) First bytes must leave immediately for a streaming UX.
        yield await emit({"type": "started", "query": query})

        # 1) Expand query (blocking LLM call) after announcing progress.
        yield await emit({"type": "status", "stage": "expanding"})

        expansion = await asyncio.to_thread(
            embedding_service.get_possible_reasons,
            query,
        )
        search_queries = [query]
        if isinstance(expansion, dict):
            search_queries.extend(expansion.get("search_queries") or [])

        unique_queries: list[str] = []
        seen_queries: set[str] = set()
        for item in search_queries:
            normalized = (item or "").strip()
            if not normalized:
                continue
            key = normalized.casefold()
            if key in seen_queries:
                continue
            seen_queries.add(key)
            unique_queries.append(normalized)

        yield await emit(
            {
                "type": "expansion",
                "original_query": query,
                "search_queries": unique_queries,
            }
        )

        best_by_id: dict[uuid.UUID, tuple[DocumentChunk, float]] = {}
        for index, search_query in enumerate(unique_queries, start=1):
            yield await emit(
                {
                    "type": "status",
                    "stage": "retrieving",
                    "query_index": index,
                    "query": search_query,
                }
            )

            try:
                query_vector = await asyncio.to_thread(
                    embedding_service.embed_text,
                    search_query,
                )
            except Exception as error:
                logger.error(
                    "Failed to embed search query (%s): %s",
                    search_query,
                    error,
                )
                continue

            matches = await asyncio.to_thread(
                chunk_repo.search_similar_for_user,
                tenant_id,
                current_user.id,
                query_vector,
                PER_QUERY_LIMIT,
            )
            for chunk, distance in matches:
                existing = best_by_id.get(chunk.id)
                if existing is None or distance < existing[1]:
                    best_by_id[chunk.id] = (chunk, distance)

        top_chunks = sorted(best_by_id.values(), key=lambda item: item[1])[
            :TOP_CHUNK_LIMIT
        ]
        yield await emit(
            {
                "type": "matches",
                "count": len(top_chunks),
                "chunks": [
                    {
                        "id": str(chunk.id),
                        "document_id": str(chunk.document_id),
                        "page_number": chunk.page_number,
                        "distance": distance,
                        "text": chunk.text,
                    }
                    for chunk, distance in top_chunks
                ],
            }
        )

        if not top_chunks:
            fallback = "No relevant documents found for your question."
            yield await emit(
                {
                    "type": "answer",
                    "content": fallback,
                }
            )
            await asyncio.to_thread(
                chat_service.create_chat,
                tenant_id,
                current_user.id,
                conversation_id,
                fallback,
                "system",
            )
            yield await emit({"type": "done"})
            return

        context = self._truncate_text(
            "\n\n".join(
                (
                    f"[document_id={chunk.document_id} page={chunk.page_number}]\n"
                    f"{chunk.text}"
                )
                for chunk, _ in top_chunks
            ),
            MAX_CONTEXT_CHARS,
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant for an enterprise document vault. "
                    "Answer the user's question using only the provided context. "
                    "Use only chunks that are clearly relevant to the question "
                    "(e.g. the same person, topic, or document the user asked about). "
                    "Ignore unrelated documents, boilerplate, HR notices, policies, "
                    "disclaimers, and footer text even if they appear in the context. "
                    "Do not invent organizational or HR contact wording. "
                    "If multiple documents are mixed, stick to the relevant one and "
                    "do not blend unrelated material into the answer. "
                    "If relevant context is incomplete, summarize what is available "
                    "and say what is missing—do not fill gaps from unrelated chunks. "
                    "Be concise and cite document_id/page when useful. "
                    "Use prior conversation only for continuity; prefer document context "
                    "for facts."
                ),
            },
        ]
        if prior_chat is not None:
            prior_role = "assistant" if prior_chat.source == "system" else "user"
            messages.append(
                {
                    "role": prior_role,
                    "content": self._truncate_text(
                        prior_chat.message,
                        MAX_HISTORY_CHARS,
                    ),
                }
            )
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Question:\n{query}\n\n"
                    f"Context:\n{context}"
                ),
            },
        )

        yield await emit({"type": "status", "stage": "generating"})

        # 3) Stream answer tokens as they arrive from the chat server.
        answer_parts: list[str] = []
        try:
            async for token in embedding_service.astream_chat_completion(messages):
                answer_parts.append(token)
                yield await emit({"type": "token", "content": token})
        except Exception as error:
            logger.exception("Chat completion stream failed")
            yield await emit(
                {
                    "type": "error",
                    "content": f"Failed to generate answer: {error}",
                }
            )
            yield await emit({"type": "done"})
            return

        full_answer = "".join(answer_parts).strip()
        if full_answer:
            await asyncio.to_thread(
                chat_service.create_chat,
                tenant_id,
                current_user.id,
                conversation_id,
                full_answer,
                "system",
            )

        yield await emit({"type": "done"})

    def delete_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> Document | None:
        document = self.repository.get_by_id(tenant_id, document_id)
        if document is None:
            return None
        return self.repository.soft_delete(document)

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError

    @staticmethod
    def _truncate_text(text: str, limit: int) -> str:
        value = (text or "").strip()
        if len(value) <= limit:
            return value
        if limit <= 1:
            return "…"
        return value[: limit - 1].rstrip() + "…"
