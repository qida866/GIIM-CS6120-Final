"""有界批量编码与幂等写入；保留旧集合，逐批恢复缺失分块。"""

import asyncio
from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid5

from qdrant_client.http import models
from src.embedding import EmbeddingRequest
from src.event_lab.encoding import normalize, unit
from src.event_lab.retrieval import Retriever


async def index_corpus(retriever: Retriever, batch_size: int = 8, limit: int | None = None) -> dict:
    if not 1 <= batch_size <= 32:
        raise ValueError("Batch size must be 1..32")
    client = await retriever.store._get_client()
    name = await retriever.collection()
    identity = await retriever.encoder.initialize()
    if not await client.collection_exists(name):
        await client.create_collection(
            name, vectors_config=models.VectorParams(size=1024, distance=models.Distance.COSINE)
        )
    info = await client.get_collection(name)
    spec = info.config.params.vectors
    if (
        not isinstance(spec, models.VectorParams)
        or spec.size != 1024
        or spec.distance != models.Distance.COSINE
    ):
        raise ValueError("Incompatible collection")
    existing, offset = set(), None
    while True:
        points, offset = await client.scroll(
            name, limit=256, offset=offset, with_payload=True, with_vectors=False
        )
        for point in points:
            payload = point.payload or {}
            if (
                payload.get("encoder_fingerprint") != identity["fingerprint"]
                or payload.get("corpus_fingerprint") != retriever.fingerprint
            ):
                raise ValueError("Existing point provenance mismatch")
            existing.add(str(point.id))
        if offset is None:
            break
    tokenizer = retriever.encoder.client._model.tokenizer
    pending, added, checked = [], 0, 0

    async def flush() -> None:
        nonlocal added
        response = await retriever.encoder.client.embed(
            EmbeddingRequest(texts=[p[1] for p in pending], normalize=True)
        )
        if response.model_name != identity["model"] or len(response.results) != len(pending):
            raise ValueError("Embedding batch identity mismatch")
        points = []
        for (key, chunk, doc), result in zip(pending, response.results, strict=True):
            payload = doc.model_dump(mode="json")
            payload.update(
                evidence_id=key,
                content_excerpt=chunk,
                encoder_fingerprint=identity["fingerprint"],
                embedding_model=identity["model"],
                corpus_fingerprint=retriever.fingerprint,
                indexed_at=datetime.now(timezone.utc).isoformat(),
            )
            points.append(
                models.PointStruct(id=key, vector=unit(result.vector).tolist(), payload=payload)
            )
        await client.upsert(name, points=points, wait=True)
        added += len(points)
        pending.clear()
        print(f"Indexed new vectors={added}; checked articles={checked}", flush=True)

    for doc in retriever.documents[:limit]:
        ids = await asyncio.to_thread(
            tokenizer.encode, normalize(doc.title + "\n" + doc.text), add_special_tokens=False
        )
        if not ids or len(ids) > 4096:
            raise ValueError("Article exceeds encoder token contract")
        for i, start in enumerate(range(0, len(ids), 320)):
            key = str(uuid5(NAMESPACE_URL, retriever.fingerprint + doc.article_id + str(i)))
            if key not in existing:
                pending.append(
                    (key, tokenizer.decode(ids[start : start + 384], skip_special_tokens=True), doc)
                )
                if len(pending) == batch_size:
                    await flush()
        checked += 1
    if pending:
        await flush()
    return {
        "collection": name,
        "articles_checked": checked,
        "new_vectors": added,
        "existing_vectors": len(existing),
    }
