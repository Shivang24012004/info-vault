import logging
import os
import re
import uuid
from datetime import datetime, timezone
from functools import lru_cache

import spacy
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.opensearch import client as opensearch_client
from app.models.DocumentChunk import DocumentChunk

logger = logging.getLogger(__name__)

INDEX = "document_chunks"

# Standard RRF constant; balances top-rank emphasis without needing score calibration.
RRF_K = 60
# Dedicated embedding model + BM25; keep channels balanced.
VECTOR_RRF_WEIGHT = 1.0
LEXICAL_RRF_WEIGHT = 1.0
# Pull a wide candidate pool, drop TOC noise, then return `limit`.
RETRIEVAL_CANDIDATE_LIMIT = int(os.getenv("RETRIEVAL_CANDIDATE_LIMIT", "30"))
MIN_CHUNK_WORDS = 12
# Query-command verbs that dilute BM25 boosts even when spaCy keeps them as VERB.
_QUERY_INTENT_LEMMAS = frozenset(
    {"please", "list", "tell", "give", "show", "find", "explain", "describe"}
)
_CONTENT_POS = frozenset({"NOUN", "PROPN", "VERB", "ADJ", "NUM"})

_ENTITY_PHRASE_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9]+(?:\s+[A-Za-z][A-Za-z0-9]+){0,3})\b"
)
_TOC_DOT_LEADER_RE = re.compile(r"(?:\.\s*){4,}|\.{4,}")
_WORD_RE = re.compile(r"[A-Za-z0-9]+")


@lru_cache(maxsize=1)
def _get_nlp():
    """Lazy-load spaCy so import fails only when retrieval actually needs NLP."""
    try:
        return spacy.load("en_core_web_sm")
    except OSError as error:
        raise RuntimeError(
            "spaCy model 'en_core_web_sm' is not installed. "
            "Run: python -m spacy download en_core_web_sm"
        ) from error


def _is_low_content(text: str) -> bool:
    """Heading-only chunks (e.g. "2. Dataset") are embedding hubs with no answer text."""
    return len(_WORD_RE.findall(text or "")) < MIN_CHUNK_WORDS


def _is_toc_like(text: str) -> bool:
    """Drop table-of-contents / dotted-leader pages that pollute hybrid recall."""
    if not text or not text.strip():
        return True

    sample = text[:4000]
    if len(_TOC_DOT_LEADER_RE.findall(sample)) >= 2:
        return True
    if sample.count(". .") >= 3:
        return True

    letters = sum(character.isalpha() for character in sample)
    periods = sample.count(".")
    if letters > 40 and periods >= 20 and periods / letters > 0.35:
        return True
    return False


class DocumentChunkRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_many(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        self.db.add_all(chunks)
        self.db.commit()
        for chunk in chunks:
            self.db.refresh(chunk)
        return chunks

    def list_by_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> list[DocumentChunk]:
        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.tenant_id == tenant_id,
                DocumentChunk.document_id == document_id,
                DocumentChunk.deleted_at.is_(None),
            )
            .order_by(DocumentChunk.page_number.asc(), DocumentChunk.created_at.asc())
        )
        return list(self.db.scalars(statement).all())

    def search_similar_for_user(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        query_vector: list[float],
        query: str | None = None,
        limit: int = 8,
    ) -> list[tuple[DocumentChunk, float]]:
        """Hybrid ACL-scoped retrieval via knn + lexical search, fused with RRF.

        Returns (chunk, distance) with lower distance = better match. Distance is
        derived from reciprocal-rank fusion so knn cosine scores and BM25 scores
        are never compared directly.
        """
        fetch_size = max(RETRIEVAL_CANDIDATE_LIMIT, limit)
        ranked_channels = self._search_channels(
            tenant_id=tenant_id,
            user_id=user_id,
            query_vector=query_vector,
            query=query,
            size=fetch_size,
        )
        return self._fuse_and_filter(ranked_channels, limit=limit)

    def soft_delete_by_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> int:
        statement = (
            update(DocumentChunk)
            .where(
                DocumentChunk.tenant_id == tenant_id,
                DocumentChunk.document_id == document_id,
                DocumentChunk.deleted_at.is_(None),
            )
            .values(deleted_at=datetime.now(timezone.utc))
        )
        result = self.db.execute(statement)
        self.db.commit()
        return result.rowcount or 0

    def update(self, chunk: DocumentChunk) -> DocumentChunk:
        self.db.commit()
        self.db.refresh(chunk)
        return chunk

    def _search_channels(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        query_vector: list[float],
        query: str | None,
        size: int,
    ) -> list[tuple[float, list[dict]]]:
        ranked_channels: list[tuple[float, list[dict]]] = []

        vector_result = opensearch_client.search(
            index=INDEX,
            body=self._prepare_for_vector_search(
                tenant_id, user_id, query_vector, size=size
            ),
        )
        ranked_channels.append(
            (VECTOR_RRF_WEIGHT, vector_result.get("hits", {}).get("hits", []))
        )

        if query and query.strip():
            exact_result = opensearch_client.search(
                index=INDEX,
                body=self._prepare_for_exact_search(
                    tenant_id, user_id, query.strip(), size=size
                ),
            )
            ranked_channels.append(
                (LEXICAL_RRF_WEIGHT, exact_result.get("hits", {}).get("hits", []))
            )

        return ranked_channels

    def _fuse_and_filter(
        self,
        ranked_channels: list[tuple[float, list[dict]]],
        limit: int,
    ) -> list[tuple[DocumentChunk, float]]:
        rrf_scores: dict[str, float] = {}
        hit_by_id: dict[str, dict] = {}

        for weight, hits in ranked_channels:
            for rank, hit in enumerate(hits, start=1):
                source = hit.get("_source") or {}
                doc_id = str(hit.get("_id") or source.get("chunk_id") or "")
                if not doc_id:
                    continue
                rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + weight / (
                    RRF_K + rank
                )
                hit_by_id.setdefault(doc_id, hit)

        if not rrf_scores:
            return []

        ranked: list[tuple[DocumentChunk, float]] = []
        for doc_id, rrf_score in sorted(
            rrf_scores.items(), key=lambda item: item[1], reverse=True
        ):
            chunk = self._chunk_from_hit(hit_by_id[doc_id])
            if chunk is None or _is_low_content(chunk.text) or _is_toc_like(chunk.text):
                continue
            # Invert RRF so callers that treat lower-as-better keep working.
            ranked.append((chunk, 1.0 / rrf_score))
            if len(ranked) >= limit:
                break
        return ranked

    @staticmethod
    def _acl_filters(tenant_id: uuid.UUID, user_id: uuid.UUID) -> list[dict]:
        return [
            {"term": {"tenant_id": str(tenant_id)}},
            {"term": {"allowed_user_ids.keyword": str(user_id)}},
        ]

    @staticmethod
    def _significant_phrases(query: str) -> list[str]:
        """Entity-like phrases used to boost lexical precision (quoted + CapWord spans)."""
        nlp = _get_nlp()
        phrases: list[str] = []
        phrases.extend(re.findall(r'"([^"]+)"', query))
        for match in _ENTITY_PHRASE_RE.finditer(query):
            phrase = match.group(1).strip()
            words = phrase.split()
            if not words:
                continue
            first = nlp(words[0])[0]
            if first.is_stop or first.lemma_.lower() in _QUERY_INTENT_LEMMAS:
                continue
            if len(words) == 1 and len(words[0]) < 4:
                continue
            phrases.append(phrase)

        unique: list[str] = []
        seen: set[str] = set()
        for phrase in phrases:
            key = phrase.casefold()
            if key in seen:
                continue
            seen.add(key)
            unique.append(phrase)
        return unique

    def _prepare_for_exact_search(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        query: str,
        size: int = 5,
    ) -> dict:
        phrases = self._significant_phrases(query)
        content_terms = self._list_important_tokens(query)

        should: list[dict] = []
        for phrase in phrases:
            word_count = len(phrase.split())
            should.append(
                {
                    "match_phrase": {
                        "text": {
                            "query": phrase,
                            "slop": 1 if word_count > 1 else 0,
                            "boost": 6.0 if word_count > 1 else 3.0,
                        }
                    }
                }
            )
        if content_terms:
            # Boost chunks that cover the non-stopword intent terms, not only the
            # entity phrase (avoids TOC / heading-only hits winning on phrase alone).
            should.append(
                {
                    "match": {
                        "text": {
                            "query": " ".join(content_terms),
                            "operator": "or",
                            "boost": 2.0,
                        }
                    }
                }
            )

        return {
            "size": size,
            "query": {
                "bool": {
                    "must": [{"match": {"text": {"query": query}}}],
                    "should": should,
                    "filter": self._acl_filters(tenant_id, user_id),
                }
            },
            "sort": [
                {"_score": {"order": "desc"}},
                {"created_at": {"order": "desc"}},
            ],
        }

    def _prepare_for_vector_search(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        query_vector: list[float],
        size: int = 5,
    ) -> dict:
        # Filter inside knn so candidates are ACL-constrained before ANN scoring.
        return {
            "size": size,
            "query": {
                "knn": {
                    "embedding": {
                        "vector": query_vector,
                        "k": size,
                        "filter": {
                            "bool": {
                                "filter": self._acl_filters(tenant_id, user_id),
                            }
                        },
                    }
                }
            },
        }

    @staticmethod
    def _chunk_from_hit(hit: dict) -> DocumentChunk | None:
        source = hit.get("_source") or {}
        try:
            chunk_id = uuid.UUID(str(hit.get("_id") or source.get("chunk_id")))
            hit_tenant_id = uuid.UUID(str(source["tenant_id"]))
            document_id = uuid.UUID(str(source["document_id"]))
            page_number = int(source.get("page_number") or 1)
            text = source.get("text") or ""
            embedding = source.get("embedding")
            created_at = datetime.fromisoformat(
                str(source["created_at"]).replace("Z", "+00:00")
            )
        except Exception as error:
            logger.error("Error processing hit: %s, hit: %s", error, hit)
            return None

        chunk = DocumentChunk(
            id=chunk_id,
            tenant_id=hit_tenant_id,
            document_id=document_id,
            page_number=page_number,
            text=text,
            embedding=embedding,
        )
        chunk.created_at = created_at
        return chunk

    @staticmethod
    def _list_important_tokens(query: str) -> list[str]:
        """Content lemmas for lexical boosts (spaCy stopwords + POS filter)."""
        important_keys: list[str] = []
        for token in _get_nlp()(query):
            if token.is_stop or token.is_punct or token.is_space:
                continue
            lemma = token.lemma_.lower()
            if lemma in _QUERY_INTENT_LEMMAS:
                continue
            if token.pos_ not in _CONTENT_POS:
                continue
            important_keys.append(lemma)

        return list(dict.fromkeys(important_keys))