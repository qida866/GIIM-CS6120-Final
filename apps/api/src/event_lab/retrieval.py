"""专用版本化语料集合；不修改新闻集合或接收远程抓取 URL。"""

import asyncio
import hashlib
import json
import os
import time
from difflib import SequenceMatcher
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from qdrant_client.http import models
from src.vector_store import QdrantVectorStore

from .encoding import Encoded, Encoder, LabError, normalize
from .schemas import CorpusDocument, Evidence, Pair, Retrieval


def near_duplicate(a: str, b: str) -> bool:
    a, b = normalize(a).casefold(), normalize(b).casefold()
    return a == b or (
        min(len(a), len(b)) >= 30
        and (a in b or b in a or SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.9)
    )


def corpus() -> tuple[list[CorpusDocument], str]:
    path = Path(os.getenv("EVENT_LAB_CORPUS_PATH", "evaluation/event_lab/corpus.jsonl"))
    raw = path.read_bytes()
    if len(raw) > 100_000_000:
        raise LabError("corpus_too_large")
    docs = [CorpusDocument.model_validate_json(line) for line in raw.splitlines() if line.strip()]
    if not docs or len(docs) > 25000 or len({d.article_id for d in docs}) != len(docs):
        raise LabError("invalid_corpus_ids_or_size")
    return docs, hashlib.sha256(raw).hexdigest()


def build_context(items: list[Evidence], budget: int) -> tuple[list[Evidence], str]:
    selected = []
    for item in items:
        candidate = selected + [item.model_copy(update={"rank": len(selected) + 1})]
        text = json.dumps([e.model_dump(mode="json") for e in candidate], ensure_ascii=False)
        if len(text.encode()) <= budget:
            selected = candidate
    return selected, json.dumps([e.model_dump(mode="json") for e in selected], ensure_ascii=False)


class Retriever:
    def __init__(self, encoder: Encoder, store: QdrantVectorStore) -> None:
        self.encoder, self.store = encoder, store
        self.documents, self.fingerprint = corpus()

    async def collection(self) -> str:
        identity = self.encoder.identity or await self.encoder.initialize()
        return "event_lab_" + identity["fingerprint"][:16] + "_" + self.fingerprint[:16]

    async def initialize_corpus(self) -> dict:
        client = await self.store._get_client()
        name = await self.collection()
        if await client.collection_exists(name):
            raise LabError("corpus_collection_exists_no_overwrite")
        points = []
        for doc in self.documents:
            encoded = await self.encoder.article(doc)
            for index, (text, vector) in enumerate(
                zip(encoded.chunks, encoded.vectors, strict=True)
            ):
                identity = str(uuid5(NAMESPACE_URL, self.fingerprint + doc.article_id + str(index)))
                payload = doc.model_dump(mode="json")
                payload.update(
                    content_excerpt=text,
                    evidence_id=identity,
                    encoder_fingerprint=self.encoder.identity["fingerprint"],
                    corpus_fingerprint=self.fingerprint,
                )
                points.append(models.PointStruct(id=identity, vector=vector, payload=payload))
        await client.create_collection(
            name, vectors_config=models.VectorParams(size=1024, distance=models.Distance.COSINE)
        )
        # 不删除或替换已有集合；中断的初始化须使用新的语料版本。
        await client.upsert(name, points=points, wait=True)
        return {
            "collection": name,
            "documents": len(self.documents),
            "chunks": len(points),
            "corpus_fingerprint": self.fingerprint,
            "encoder": self.encoder.identity,
        }

    async def retrieve(self, pair: Pair, a: Encoded, b: Encoded) -> Retrieval:
        start = time.perf_counter()
        try:
            async with asyncio.timeout(15):
                result = await self._retrieve(pair, a, b)
        except (TimeoutError, OSError, ValueError, RuntimeError):
            result = Retrieval(
                status="UNAVAILABLE", warnings=["retrieval_unavailable_or_incompatible"]
            )
        except Exception:
            result = Retrieval(status="UNAVAILABLE", warnings=["vector_database_unavailable"])
        result.latency_ms = (time.perf_counter() - start) * 1000
        result.corpus_fingerprint = self.fingerprint
        return result

    async def _retrieve(self, pair: Pair, a: Encoded, b: Encoded) -> Retrieval:
        client = await self.store._get_client()
        name = await self.collection()
        if not await client.collection_exists(name):
            return Retrieval(status="EMPTY_CORPUS", warnings=["run_corpus_initialization"])
        filters = [
            models.FieldCondition(
                key="published_at", range=models.DatetimeRange(lte=pair.as_of, gte=pair.since)
            ),
            models.FieldCondition(
                key="encoder_fingerprint",
                match=models.MatchValue(value=self.encoder.identity["fingerprint"]),
            ),
        ]
        if pair.include_undated:
            filters[0] = models.Filter(
                should=[
                    filters[0],
                    models.IsNullCondition(is_null=models.PayloadField(key="published_at")),
                ]
            )
        if pair.languages:
            filters.append(
                models.FieldCondition(key="language", match=models.MatchAny(any=pair.languages))
            )
        if pair.sources:
            filters.append(
                models.FieldCondition(key="source", match=models.MatchAny(any=pair.sources))
            )
        candidates = {}
        for encoded in (a, b):
            found = await client.query_points(
                name,
                query=encoded.pooled,
                limit=50,
                score_threshold=pair.similarity_threshold,
                query_filter=models.Filter(must=filters),
                with_payload=True,
            )
            for point in found.points:
                doc = point.payload
                if not doc or doc.get("corpus_fingerprint") != self.fingerprint:
                    raise LabError("corpus_fingerprint_mismatch")
                if doc["article_id"] in {pair.article_a.article_id, pair.article_b.article_id}:
                    continue
                if any(
                    near_duplicate(doc["title"] + " " + doc["text"], text)
                    for text in (a.text, b.text)
                ):
                    continue
                item = Evidence(
                    evidence_id=doc["evidence_id"],
                    article_id=doc["article_id"],
                    title=doc["title"],
                    language=doc["language"],
                    published_at=doc["published_at"],
                    source=doc["source"],
                    source_url=doc["source_url"],
                    retrieval_score=point.score,
                    content_excerpt=doc["content_excerpt"],
                    rank=1,
                    license_url=doc.get("license_url"),
                )
                previous = candidates.get(item.article_id)
                if previous is None or item.retrieval_score > previous.retrieval_score:
                    candidates[item.article_id] = item
        ranked = sorted(candidates.values(), key=lambda x: (-x.retrieval_score, x.evidence_id))
        unique = []
        for item in ranked:
            if not any(near_duplicate(item.content_excerpt, e.content_excerpt) for e in unique):
                unique.append(item)
        selected, text = build_context(unique[: pair.top_k], pair.context_budget)
        status = "SUCCESS" if selected else "BUDGET_EXCEEDED" if unique else "NO_EVIDENCE"
        warnings = ["citation_identifiers_are_not_semantic_truth_verification"]
        if any(e.published_at is None for e in selected):
            warnings.append("undated_evidence_temporal_eligibility_unverified")
        if len(selected) < min(len(unique), pair.top_k):
            warnings.append("context_items_omitted_for_budget")
        return Retrieval(
            status=status,
            evidence=selected,
            context=text,
            context_token_upper_bound=len(text.encode()),
            warnings=warnings,
        )
