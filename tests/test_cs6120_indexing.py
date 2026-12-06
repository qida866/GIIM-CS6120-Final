"""真实临时 Qdrant 集合上的幂等性与逐点校验；编码器为模拟。"""

import os
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from qdrant_client import AsyncQdrantClient
from src.cs6120.indexing import index_corpus
from src.cs6120.corpus_audit import point_valid
from src.event_lab.schemas import CorpusDocument


async def test_real_qdrant_resume_preserves_unique_articles() -> None:
    client = AsyncQdrantClient(url=os.environ["QDRANT_URL"])
    name = "test_cs6120_" + uuid4().hex
    doc = CorpusDocument(
        article_id="test",
        text="one " * 400,
        title="real-service fixture",
        language="en",
        source="Test",
        source_url="https://news.example.org/story",
        published_at=None,
        permission="authored_synthetic",
        provenance="Mock vector, actual isolated Qdrant",
        event_chain_id="t",
    )
    tokenizer = SimpleNamespace(
        encode=lambda *a, **k: list(range(400)), decode=lambda ids, **k: "chunk " + str(ids[0])
    )
    embed = AsyncMock(
        side_effect=lambda r: SimpleNamespace(
            model_name="BAAI/bge-m3",
            results=[SimpleNamespace(vector=[1.0] + [0.0] * 1023) for _ in r.texts],
        )
    )
    encoder = SimpleNamespace(
        initialize=AsyncMock(return_value={"model": "BAAI/bge-m3", "fingerprint": "encoder"}),
        client=SimpleNamespace(_model=SimpleNamespace(tokenizer=tokenizer), embed=embed),
    )
    retriever = SimpleNamespace(
        encoder=encoder,
        store=SimpleNamespace(_get_client=AsyncMock(return_value=client)),
        collection=AsyncMock(return_value=name),
        fingerprint="corpus",
        documents=[doc],
    )
    try:
        first = await index_corpus(retriever, batch_size=1)
        assert first["new_vectors"] == 2
        second = await index_corpus(retriever, batch_size=1)
        assert second["new_vectors"] == 0 and embed.await_count == 2
        points, _ = await client.scroll(name, with_payload=True, with_vectors=True)
        assert len({p.payload["article_id"] for p in points}) == 1
        assert all(point_valid(p, {"test": doc}, "corpus")[0] for p in points)
        points[0].vector = [float("nan")] * 1024
        assert point_valid(points[0], {"test": doc}, "corpus")[1] == "invalid_vector"
        await client.set_payload(
            name, {"encoder_fingerprint": "changed"}, points=[points[1].id], wait=True
        )
        with pytest.raises(ValueError, match="provenance"):
            await index_corpus(retriever)
    finally:
        if await client.collection_exists(name):
            await client.delete_collection(name)
        await client.close()
