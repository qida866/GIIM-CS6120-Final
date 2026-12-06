"""分词分块与稠密编码；文章均值池化，检索保留分块向量。"""

import asyncio
import hashlib
import json
import time
import unicodedata
from dataclasses import dataclass

import numpy as np

from src.embedding import EmbeddingClient, EmbeddingRequest
from .schemas import Article, Encoding


class LabError(RuntimeError):
    pass


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).split())


def unit(vector: list[float] | np.ndarray, dimension: int = 1024) -> np.ndarray:
    array = np.asarray(vector, dtype=np.float64)
    if array.shape != (dimension,) or not np.isfinite(array).all() or np.linalg.norm(array) < 1e-10:
        raise LabError("invalid_embedding_dimension_or_values")
    return array / np.linalg.norm(array)


@dataclass
class Encoded:
    text: str
    chunks: list[str]
    vectors: list[list[float]]
    pooled: list[float]
    tokens: int


class Encoder:
    def __init__(self, client: EmbeddingClient) -> None:
        self.client = client
        self.identity: dict | None = None
        self.cache: dict[str, Encoded] = {}
        self.lock = asyncio.Lock()

    async def initialize(self) -> dict:
        if self.identity is None or self.client._model is None:
            await asyncio.to_thread(self.client._ensure_model_loaded)
            model = self.client._model
            revision = getattr(model[0].auto_model.config, "_commit_hash", None)
            if not revision:
                raise LabError("embedding_snapshot_revision_unavailable")
            dimension = model.get_sentence_embedding_dimension()
            if dimension != 1024 or self.client._model_name != "BAAI/bge-m3":
                raise LabError("lab_requires_versioned_bge_m3_1024")
            spec = dict(
                model=self.client._model_name,
                revision=revision,
                dimension=dimension,
                chunk_tokens=384,
                stride=320,
                normalization="nfkc-whitespace-mean-unit-v1",
            )
            spec["fingerprint"] = hashlib.sha256(
                json.dumps(spec, sort_keys=True).encode()
            ).hexdigest()
            if self.identity and self.identity["fingerprint"] != spec["fingerprint"]:
                raise LabError("embedding_identity_changed_after_reload")
            self.identity = spec
        return self.identity

    async def article(self, article: Article) -> Encoded:
        await self.initialize()
        text = normalize(article.title + "\n" + article.text)
        key = hashlib.sha256(text.encode()).hexdigest()
        async with self.lock:
            if key in self.cache:
                return self.cache[key]
            tokenizer = self.client._model.tokenizer
            ids = await asyncio.to_thread(tokenizer.encode, text, add_special_tokens=False)
            if not ids or len(ids) > 4096:
                raise LabError("article_token_limit_4096")
            chunks = [
                tokenizer.decode(ids[i : i + 384], skip_special_tokens=True)
                for i in range(0, len(ids), 320)
            ]
            result = await self.client.embed(EmbeddingRequest(texts=chunks, normalize=True))
            if result.model_name != self.identity["model"] or len(result.results) != len(chunks):
                raise LabError("embedding_model_or_batch_mismatch")
            vectors = [unit(r.vector).tolist() for r in result.results]
            pooled = unit(np.mean(vectors, axis=0)).tolist()
            encoded = Encoded(text, chunks, vectors, pooled, len(ids))
            if len(self.cache) >= 32:
                self.cache.pop(next(iter(self.cache)))
            self.cache[key] = encoded
            return encoded

    async def pair(self, a: Article, b: Article) -> tuple[Encoding, Encoded, Encoded]:
        start = time.perf_counter()
        ea, eb = await self.article(a), await self.article(b)
        identity = await self.initialize()
        return (
            Encoding(
                model=identity["model"],
                revision=identity["revision"],
                fingerprint=identity["fingerprint"],
                dimension=1024,
                semantic_similarity=float(np.clip(np.dot(ea.pooled, eb.pooled), -1, 1)),
                input_tokens=[ea.tokens, eb.tokens],
                chunks=[len(ea.chunks), len(eb.chunks)],
                latency_ms=(time.perf_counter() - start) * 1000,
            ),
            ea,
            eb,
        )
