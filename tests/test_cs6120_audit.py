"""核验按独立文章计数，不能以分块数量达到语料目标。"""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from qdrant_client.http import models
from sqlalchemy.ext.asyncio import AsyncSession
from src.cs6120.corpus_audit import audit
from src.event_lab.schemas import CorpusDocument


async def test_audit_counts_unique_real_articles_not_chunks() -> None:
    doc = CorpusDocument(
        article_id="actual",
        title="Actual story",
        text="Public text",
        language="en",
        source="Wikinews",
        source_url="https://en.wikinews.org/wiki/Actual",
        published_at=None,
        permission="licensed",
        provenance="Test fixture only",
        event_chain_id="chain",
    )
    payload = {
        **doc.model_dump(mode="json"),
        "corpus_fingerprint": "corpus",
        "encoder_fingerprint": "encoder",
        "embedding_model": "BAAI/bge-m3",
        "indexed_at": datetime.now(timezone.utc).isoformat(),
    }
    point = SimpleNamespace(payload=payload, vector=[1.0] + [0.0] * 1023)
    orphan = SimpleNamespace(payload={**payload, "article_id": "unknown"}, vector=point.vector)
    client = SimpleNamespace(
        get_collection=AsyncMock(
            return_value=SimpleNamespace(
                config=SimpleNamespace(
                    params=SimpleNamespace(
                        vectors=models.VectorParams(size=1024, distance=models.Distance.COSINE)
                    )
                )
            )
        ),
        scroll=AsyncMock(return_value=([point, point, orphan], None)),
    )
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(mappings=lambda: [])))
    result = await audit(session, client, "test", [doc], "corpus")
    assert result["total_vectors"] == 3 and result["valid_dense_vectors"] == 2
    assert result["unique_real_indexed_articles"] == 1 and result["indexed_article_ids"] == 1
    assert result["invalid_vectors"] == {"orphan_or_wrong_corpus": 1}
    assert result["coverage"] == 1 and result["target_reached"] is False


async def test_actual_postgres_statistics_query(db_session: AsyncSession) -> None:
    client = SimpleNamespace(
        get_collection=AsyncMock(
            return_value=SimpleNamespace(
                config=SimpleNamespace(
                    params=SimpleNamespace(
                        vectors=models.VectorParams(size=1024, distance=models.Distance.COSINE)
                    )
                )
            )
        ),
        scroll=AsyncMock(return_value=([], None)),
    )
    result = await audit(db_session, client, "empty-test", [], "corpus")
    assert result["database"][0]["total_articles"] >= 0
    assert result["indexed_article_ids"] == 0
    assert result["target_reached"] is False
    assert all("publication_month" in row for row in result["database_dates"])
