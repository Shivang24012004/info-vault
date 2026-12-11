import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator

from sqlalchemy.orm import Session

from app.models.Chat import Chat
from app.models.DocumentChunk import DocumentChunk
from app.models.User import User
from app.repositories.ChatRepository import ChatRepository
from app.repositories.ConversationRepository import ConversationRepository
from app.repositories.DocumentChunkRepository import DocumentChunkRepository
from app.repositories.TenantRepository import TenantRepository
from app.services.EmbeddingService import EmbeddingService

logger = logging.getLogger(__name__)

# Wide per-query candidate pool; final context kept small after multi-query RRF.
TOP_CHUNK_LIMIT = 8
PER_QUERY_LIMIT = 30
MAX_HISTORY_CHARS = 800
MAX_CONTEXT_CHARS = 6000

# Reciprocal-rank fusion across expanded queries. Original query is weighted
# higher so paraphrase noise cannot dominate the final context set.
MULTI_QUERY_RRF_K = 60
ORIGINAL_QUERY_RRF_WEIGHT = 2.0
EXPANSION_QUERY_RRF_WEIGHT = 1.0

# RAG_SYSTEM_PROMPT = (
#     "You are a helpful assistant for an enterprise document vault. "
#     "Answer the user's question using only the provided context. "
#     "Use only chunks that are clearly relevant to the question "
#     "(e.g. the same person, topic, or document the user asked about). "
#     "Ignore unrelated documents, boilerplate, HR notices, policies, "
#     "disclaimers, and footer text even if they appear in the context. "
#     "Do not invent organizational or HR contact wording. "
#     "If multiple documents are mixed, stick to the relevant one and "
#     "do not blend unrelated material into the answer. "
#     "If relevant context is incomplete, summarize what is available "
#     "and say what is missing—do not fill gaps from unrelated chunks. "
#     "Be concise and cite document_id/page when useful. "
#     "Use prior conversation only for continuity; prefer document context "
#     "for facts."
#     "Also take care of created_at timestamps that appears in the context."
#     "So that in case of multiple chunks from the same document, you can use the created_at"
#     "timestamp to determine which chunk is more recent and relevant to the user's question."
# )


RAG_SYSTEM_PROMPT = (
    "You are a helpful assistant for an enterprise document vault. "
    "Answer the user's question using only the provided document context. "
    
    "Prioritize chunks that are directly relevant to the question, "
    "considering the same person, entity, topic, document, or event. "
    "Do not rely on keyword overlap alone to determine relevance. "
    "Ignore unrelated content, even if it shares similar keywords. "
    
    "If multiple documents are present, evaluate their relevance "
    "independently and do not combine information from unrelated sources. "
    "For questions requiring reasoning or synthesis, combine evidence "
    "from multiple relevant chunks only when contextually connected. "
    "Distinguish explicitly stated facts from derived conclusions. "
    
    "Pay attention to created_at and other available timestamps. "
    "When multiple chunks contain information about the same subject, "
    "consider their timestamps and document versions to determine "
    "which information is more recent and applicable. Do not assume "
    "that newer information automatically supersedes older information. "
    "Distinguish document creation dates from actual event or "
    "effective dates. "
    
    "If relevant documents contain conflicting information, do not "
    "silently choose or combine them. Prefer explicitly superseding "
    "or newer applicable information when supported by the context; "
    "otherwise, clearly mention the conflict. "
    
    "If relevant context is incomplete, summarize what is available "
    "and clearly state what is missing. Never fill gaps using unrelated "
    "chunks, assumptions, or external knowledge. "
    
    "Be concise, directly address the question, and cite document_id "
    "and page_number when available. Use prior conversation only "
    "for understanding intent and continuity; prefer document context "
    "for factual information."
)

NO_MATCH_FALLBACK = "No relevant documents found for your question."


class TenantNotFoundError(Exception):
    pass


class ConversationNotFoundError(Exception):
    pass


class ChatService:
    """Persists chat turns and streams RAG answers over NDJSON."""

    def __init__(self, db: Session):
        self.db = db
        self.repository = ChatRepository(db)
        self.conversations = ConversationRepository(db)
        self.tenants = TenantRepository(db)
        self.chunks = DocumentChunkRepository(db)
        self.embeddings = EmbeddingService()

    def create_chat(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        message: str,
        source: str = "user",
    ) -> Chat:
        self._require_tenant(tenant_id)
        self._require_conversation(tenant_id, user_id, conversation_id)
        if source not in {"user", "system"}:
            raise ValueError("source must be 'user' or 'system'")
        return self.repository.create(
            tenant_id=tenant_id,
            conversation_id=conversation_id,
            message=message.strip(),
            source=source,
        )

    def list_chats(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        next_sequence_number: int = 0,
        limit: int = 100,
    ) -> list[Chat]:
        self._require_tenant(tenant_id)
        self._require_conversation(tenant_id, user_id, conversation_id)
        return self.repository.list_chats(
            tenant_id=tenant_id,
            conversation_id=conversation_id,
            next_sequence_number=next_sequence_number,
            limit=limit,
        )

    def get_latest_chat(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> Chat | None:
        self._require_tenant(tenant_id)
        self._require_conversation(tenant_id, user_id, conversation_id)
        return self.repository.get_latest(
            tenant_id=tenant_id,
            conversation_id=conversation_id,
        )

    async def chat_response(
        self,
        tenant_id: uuid.UUID,
        query: str,
        conversation_id: uuid.UUID,
        current_user: User,
    ) -> AsyncIterator[str]:
        """Stream an NDJSON RAG answer for a user query in a conversation."""
        # Load prior turn before saving the current user message.
        try:
            prior_chat = await asyncio.to_thread(
                self.get_latest_chat,
                tenant_id,
                current_user.id,
                conversation_id,
            )
            await asyncio.to_thread(
                self.create_chat,
                tenant_id,
                current_user.id,
                conversation_id,
                query,
                "user",
            )
        except ConversationNotFoundError:
            yield self._ndjson(
                {
                    "type": "error",
                    "content": "Conversation not found",
                }
            )
            yield self._ndjson({"type": "done"})
            return

        yield self._ndjson({"type": "status", "stage": "expanding"})

        search_queries = await self._expand_search_queries(query)
        yield self._ndjson(
            {
                "type": "expansion",
                "original_query": query,
                "search_queries": search_queries,
            }
        )

        top_chunks = await self._retrieve_top_chunks(
            tenant_id=tenant_id,
            user_id=current_user.id,
            search_queries=search_queries,
        )
        yield self._ndjson(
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
            yield self._ndjson({"type": "answer", "content": NO_MATCH_FALLBACK})
            await asyncio.to_thread(
                self.create_chat,
                tenant_id,
                current_user.id,
                conversation_id,
                NO_MATCH_FALLBACK,
                "system",
            )
            yield self._ndjson({"type": "done"})
            return

        messages = self._build_rag_messages(
            query=query,
            top_chunks=top_chunks,
            prior_chat=prior_chat,
        )

        yield self._ndjson({"type": "status", "stage": "generating"})

        answer_parts: list[str] = []
        try:
            async for token in self.embeddings.astream_chat_completion(messages):
                answer_parts.append(token)
                yield self._ndjson({"type": "token", "content": token})
        except Exception as error:
            logger.exception("Chat completion stream failed")
            yield self._ndjson(
                {
                    "type": "error",
                    "content": f"Failed to generate answer: {error}",
                }
            )
            yield self._ndjson({"type": "done"})
            return

        full_answer = "".join(answer_parts).strip()
        if full_answer:
            await asyncio.to_thread(
                self.create_chat,
                tenant_id,
                current_user.id,
                conversation_id,
                full_answer,
                "system",
            )

        yield self._ndjson({"type": "done"})

    async def _expand_search_queries(self, query: str) -> list[str]:
        expansion = await asyncio.to_thread(
            self.embeddings.get_possible_reasons,
            query,
        )
        raw_queries = [query]
        if isinstance(expansion, dict):
            raw_queries.extend(expansion.get("search_queries") or [])
        return self._dedupe_queries(raw_queries)

    async def _retrieve_top_chunks(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        search_queries: list[str],
    ) -> list[tuple[DocumentChunk, float]]:
        """Fuse expansion result lists with weighted multi-query RRF.

        Do not min() per-query distances: those scores are only ranked within a
        single query's candidate set.
        """
        rrf_scores: dict[uuid.UUID, float] = {}
        chunk_by_id: dict[uuid.UUID, DocumentChunk] = {}

        for index, search_query in enumerate(search_queries):
            try:
                query_vector = await asyncio.to_thread(
                    self.embeddings.embed_query,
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
                self.chunks.search_similar_for_user,
                tenant_id,
                user_id,
                query_vector,
                search_query,
                PER_QUERY_LIMIT,
            )
            query_weight = (
                ORIGINAL_QUERY_RRF_WEIGHT
                if index == 0
                else EXPANSION_QUERY_RRF_WEIGHT
            )
            for rank, (chunk, _distance) in enumerate(matches, start=1):
                rrf_scores[chunk.id] = rrf_scores.get(chunk.id, 0.0) + (
                    query_weight / (MULTI_QUERY_RRF_K + rank)
                )
                chunk_by_id[chunk.id] = chunk

        return [
            (chunk_by_id[chunk_id], 1.0 / score)
            for chunk_id, score in sorted(
                rrf_scores.items(),
                key=lambda item: item[1],
                reverse=True,
            )[:TOP_CHUNK_LIMIT]
        ]

    def _build_rag_messages(
        self,
        query: str,
        top_chunks: list[tuple[DocumentChunk, float]],
        prior_chat: Chat | None,
    ) -> list[dict[str, str]]:
        context = self._truncate_text(
            "\n\n".join(
                (
                    f"[document_id={chunk.document_id} page={chunk.page_number}]\n"
                    f"{chunk.text}\n"
                    f"[created_at={chunk.created_at}]"
                )
                for chunk, _ in top_chunks
            ),
            MAX_CONTEXT_CHARS,
        )

        messages: list[dict[str, str]] = [
            {"role": "system", "content": RAG_SYSTEM_PROMPT},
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
                "content": f"Question:\n{query}\n\nContext:\n{context}",
            }
        )
        return messages

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError

    def _require_conversation(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> None:
        conversation = self.conversations.get_by_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )
        if conversation is None:
            raise ConversationNotFoundError

    @staticmethod
    def _ndjson(payload: dict) -> str:
        return json.dumps(payload, default=str) + "\n"

    @staticmethod
    def _dedupe_queries(raw_queries: list[str]) -> list[str]:
        search_queries: list[str] = []
        seen: set[str] = set()
        for item in raw_queries:
            normalized = (item or "").strip()
            if not normalized:
                continue
            key = normalized.casefold()
            if key in seen:
                continue
            seen.add(key)
            search_queries.append(normalized)
        return search_queries

    @staticmethod
    def _truncate_text(text: str, limit: int) -> str:
        value = (text or "").strip()
        if len(value) <= limit:
            return value
        if limit <= 1:
            return "…"
        return value[: limit - 1].rstrip() + "…"
