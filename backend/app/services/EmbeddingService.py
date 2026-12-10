import hashlib
import json
import logging
import math
import os
import re
from collections.abc import AsyncIterator, Iterator
from typing import Any, Sequence

import httpx

EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "768"))
LLAMA_SERVER_URL = os.getenv("LLAMA_SERVER_URL", "http://127.0.0.1:8080").rstrip("/")
CHAT_SERVER_URL = os.getenv("CHAT_SERVER_URL", LLAMA_SERVER_URL).rstrip("/")

# Dedicated embedding model (not a chat LLM). Qwen3-Embedding supports MRL 768.
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0"
)
CHAT_MODEL = os.getenv("CHAT_MODEL", "Qwen/Qwen3-1.7B-GGUF:Q8_0")

QUERY_INSTRUCTION = (
    "Instruct: Given a question, retrieve passages from the document that "
    "answer the question"
)

EMBEDDING_ALLOW_FALLBACK = os.getenv(
    "EMBEDDING_ALLOW_FALLBACK", "false"
).strip().lower() in {"1", "true", "yes", "on"}


QUERY_EXPANSION_SYSTEM_PROMPT = (
    "You are an advanced query decomposition engine "
    "specialized in enterprise document retrieval (RAG). "
    "Your task is to analyze the user's question and generate "
    "focused, independent search queries that collectively cover "
    "all the information required to answer the original question. "
    "Identify distinct information requirements, concepts, entities, "
    "relationships, conditions, and constraints. Break complex or "
    "multi-part questions into smaller, independently searchable "
    "queries. Each query must target a specific piece of information "
    "needed to answer the original question. Preserve specific names, "
    "identifiers, dates, numbers, technical terminology, and constraints. "
    "Ensure that the generated queries collectively retain the original "
    "question's intent. Avoid redundant, overlapping, vague, or overly "
    "broad queries. Do not introduce unsupported assumptions or unrelated "
    "concepts. Do not generate alternative phrasings merely to increase "
    "the number of queries. Do not attempt to answer the original question. "
    "Generate a maximum of 5 search queries, using only as many as necessary. "
    "If the original query is simple and does not require decomposition, "
    "return an empty search_queries array. "
    'Return strictly valid JSON in this format: {"original_query": '
    '"Original user question", "search_queries": ["Search query 1", '
    '"Search query 2", "Search query 3"]}. Do not include '
    "explanations, markdown, or additional text."
)

logger = logging.getLogger(__name__)

_JSON_FENCE_RE = re.compile(
    r"^\s*```(?:json)?\s*(.*?)\s*```\s*$",
    re.IGNORECASE | re.DOTALL,
)


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def _coerce_embedding(vector: Sequence[float], dimensions: int) -> list[float]:
    """Normalize to the configured width for a dedicated embedding model.

    Qwen3-Embedding uses Matryoshka Representation Learning: when the server
    returns a wider vector (e.g. 1024), the leading `dimensions` are a valid
    embedding. Zero-padding short vectors is rejected — that was a chat-model
    workaround and destroys similarity geometry.
    """
    values = list(vector)
    if len(values) == dimensions:
        return _l2_normalize(values)
    if len(values) > dimensions:
        return _l2_normalize(values[:dimensions])
    raise RuntimeError(
        f"Embedding dimension mismatch: got {len(values)}, expected {dimensions}. "
        "Serve a dedicated embedding model (e.g. Qwen3-Embedding) and reindex."
    )


def _fallback_embedding(text: str, dimensions: int) -> list[float]:
    """Deterministic local embedding used only when fallback is enabled."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values: list[float] = []
    while len(values) < dimensions:
        digest = hashlib.sha256(digest).digest()
        values.extend((byte / 255.0) * 2 - 1 for byte in digest)
    return _l2_normalize(values[:dimensions])


def _parse_json_content(content: str) -> Any:
    text = (content or "").strip()
    match = _JSON_FENCE_RE.match(text)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


def _token_from_sse_line(line: str) -> str | None:
    if not line:
        return None

    data = line[6:].strip() if line.startswith("data: ") else line.strip()
    if not data or data == "[DONE]":
        return None

    try:
        chunk = json.loads(data)
    except json.JSONDecodeError:
        return None

    choices = chunk.get("choices") or []
    if not choices:
        return None

    delta = choices[0].get("delta") or {}
    content = delta.get("content")
    return content if content else None


class EmbeddingService:
    """Talks to local embedding + chat servers (OpenAI-compatible HTTP APIs)."""

    def __init__(
        self,
        base_url: str | None = None,
        chat_base_url: str | None = None,
        model: str | None = None,
        dimensions: int | None = None,
        timeout_seconds: float = 120.0,
        allow_fallback: bool | None = None,
    ):
        self.base_url = (base_url or LLAMA_SERVER_URL).rstrip("/")
        self.chat_base_url = (chat_base_url or CHAT_SERVER_URL or self.base_url).rstrip(
            "/"
        )
        self.model = model or EMBEDDING_MODEL
        self.chat_model = CHAT_MODEL
        self.dimensions = dimensions or EMBEDDING_DIMENSIONS
        self.timeout_seconds = timeout_seconds
        self.allow_fallback = (
            EMBEDDING_ALLOW_FALLBACK if allow_fallback is None else allow_fallback
        )

    # ── Embeddings ──────────────────────────────────────────────────────────

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        payload = {
            "model": self.model,
            "input": texts,
            # Ask the server for MRL width when supported (OpenAI-compatible).
            "dimensions": self.dimensions,
        }
        try:
            body = self._post_json(f"{self.base_url}/v1/embeddings", payload)
        except Exception as error:
            if not self.allow_fallback:
                raise
            logger.warning(
                "Embedding server unavailable (%s); using deterministic local fallback",
                error,
            )
            return [
                _fallback_embedding(text, self.dimensions) for text in texts
            ]

        items = body.get("data") or []
        items = sorted(items, key=lambda item: item.get("index", 0))
        if len(items) != len(texts):
            raise RuntimeError(
                f"Embedding service returned {len(items)} vectors for {len(texts)} inputs"
            )

        embeddings: list[list[float]] = []
        for item in items:
            embedding = item.get("embedding")
            if not isinstance(embedding, list) or not embedding:
                raise RuntimeError("Embedding service returned an empty embedding")
            embeddings.append(_coerce_embedding(embedding, self.dimensions))
        return embeddings

    def embed_text(self, text: str) -> list[float]:
        vectors = self.embed_texts([text])
        if not vectors:
            raise RuntimeError("Failed to embed text")
        return vectors[0]

    def embed_query(self, query: str) -> list[float]:
        # Qwen3-Embedding is asymmetric: queries need the instruction prefix,
        # documents are embedded as-is.
        return self.embed_text(f"{QUERY_INSTRUCTION}\nQuery: {query}")

    # ── Query expansion ─────────────────────────────────────────────────────

    def get_possible_reasons(self, query: str) -> dict[str, Any]:
        """Expand a user question into alternate search queries for RAG recall."""
        payload = self._chat_payload(
            messages=[
                {"role": "system", "content": QUERY_EXPANSION_SYSTEM_PROMPT},
                {"role": "user", "content": query},
            ],
            temperature=0.7,
            max_tokens=1024,
            stream=False,
        )

        try:
            body = self._post_json(
                f"{self.chat_base_url}/v1/chat/completions",
                payload,
            )
            content = body["choices"][0]["message"]["content"]
            parsed = _parse_json_content(content)
            if isinstance(parsed, dict):
                return parsed
            raise ValueError("Query expansion response was not a JSON object")
        except Exception as error:
            logger.error("Query expansion unavailable (%s)", error)
            return {
                "original_query": query,
                "search_queries": [query],
            }

    # ── Chat completions ────────────────────────────────────────────────────

    def stream_chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Iterator[str]:
        payload = self._chat_payload(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        with httpx.Client(timeout=self.timeout_seconds) as client:
            with client.stream(
                "POST",
                f"{self.chat_base_url}/v1/chat/completions",
                json=payload,
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    token = _token_from_sse_line(line)
                    if token is not None:
                        yield token

    async def astream_chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        payload = self._chat_payload(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        timeout = httpx.Timeout(self.timeout_seconds, read=self.timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST",
                f"{self.chat_base_url}/v1/chat/completions",
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    token = _token_from_sse_line(line)
                    if token is not None:
                        yield token

    def _chat_payload(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        stream: bool,
    ) -> dict[str, Any]:
        return {
            "model": self.chat_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

    def _post_json(self, url: str, payload: dict[str, Any]) -> dict[str, Any]:
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            return response.json()
