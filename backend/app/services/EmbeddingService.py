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
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "huggingface.co/qwen/qwen3-1.7b-gguf:Q8_0")
EMBEDDING_ALLOW_FALLBACK = os.getenv(
    "EMBEDDING_ALLOW_FALLBACK", "false"
).strip().lower() in {"1", "true", "yes", "on"}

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


def _fit_dimensions(vector: Sequence[float], dimensions: int) -> list[float]:
    values = list(vector)
    if len(values) == dimensions:
        return values
    if len(values) > dimensions:
        return _l2_normalize(values[:dimensions])
    return values + [0.0] * (dimensions - len(values))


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


class EmbeddingService:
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
        self.dimensions = dimensions or EMBEDDING_DIMENSIONS
        self.timeout_seconds = timeout_seconds
        self.allow_fallback = (
            EMBEDDING_ALLOW_FALLBACK if allow_fallback is None else allow_fallback
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        payload = {
            "model": self.model,
            "input": texts,
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(
                    f"{self.base_url}/v1/embeddings",
                    json=payload,
                )
                response.raise_for_status()
                body = response.json()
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
            embeddings.append(_fit_dimensions(embedding, self.dimensions))
        return embeddings

    def embed_text(self, text: str) -> list[float]:
        vectors = self.embed_texts([text])
        if not vectors:
            raise RuntimeError("Failed to embed text")
        return vectors[0]

    def get_possible_reasons(self, query: str) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an advanced semantic search query expansion engine "
                        "specialized in enterprise document retrieval (RAG). Your task "
                        "is to analyze the user's question and generate 4-5 high-quality, "
                        "semantically diverse search queries that maximize the probability "
                        "of retrieving relevant document chunks using embedding similarity. "
                        "Understand the user's intent, identify key concepts, entities, "
                        "terminology, relationships, synonyms, and alternative technical "
                        "terms. Approach the information requirement from different "
                        "perspectives. Preserve specific names, identifiers, dates, "
                        "numbers, and constraints. Avoid redundant queries, unsupported "
                        "assumptions, unrelated concepts, and simple rephrasing. If the "
                        "original query is already precise, generate fewer variations. "
                        'Return strictly valid JSON in this format: {"original_query": '
                        '"Original user question", "search_queries": ["Search query 1", '
                        '"Search query 2", "Search query 3"]}. Do not include '
                        "explanations, markdown, or additional text."
                    ),
                },
                {
                    "role": "user",
                    "content": query,
                },
            ],
            "temperature": 0.7,
            "max_tokens": 1024,
            "stream": False,
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(
                    f"{self.chat_base_url}/v1/chat/completions",
                    json=payload,
                )
                response.raise_for_status()
                body = response.json()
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

    def stream_chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Iterator[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            with client.stream(
                "POST",
                f"{self.chat_base_url}/v1/chat/completions",
                json=payload,
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    token = self._token_from_sse_line(line)
                    if token is not None:
                        yield token

    async def astream_chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        timeout = httpx.Timeout(self.timeout_seconds, read=self.timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST",
                f"{self.chat_base_url}/v1/chat/completions",
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    token = self._token_from_sse_line(line)
                    if token is not None:
                        yield token

    @staticmethod
    def _token_from_sse_line(line: str) -> str | None:
        if not line:
            return None
        if line.startswith("data: "):
            data = line[6:].strip()
        else:
            data = line.strip()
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
