from FlagEmbedding import FlagReranker
from app.models.DocumentChunk import DocumentChunk

_RERANKER = None

class RerankerService:
    def __init__(self):
        global _RERANKER
        if _RERANKER is None:
            _RERANKER = FlagReranker(
                "BAAI/bge-reranker-v2-m3",
                use_fp16=True
            )
        self.reranker = _RERANKER

    def rerank(
            self,
            query: str,
            chunks: list[tuple[DocumentChunk, float]]):

        if not chunks:
            return chunks

        chunks_text = []
        for chunk, score in chunks:
            chunks_text.append(chunk.text)

        pairs = []
        for chunk_text in chunks_text:
            pairs.append((query, chunk_text))

        scores = self.reranker.compute_score(pairs, batch_size=8)
        if isinstance(scores, (int, float)):
            scores = [scores]

        for index, (chunk, _) in enumerate(chunks):
            chunks[index] = (chunk, scores[index])

        chunks.sort(key=lambda x: x[1], reverse=True)
        return chunks
