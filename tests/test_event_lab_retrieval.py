"""查询过滤、排序、去重与上下文的回归。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from src.event_lab.encoding import Encoded
from src.event_lab.retrieval import Retriever
from src.event_lab.schemas import Article, Pair

from typing import Any


async def test_rank_filters_and_input_exclusion() -> None:
    encoder = SimpleNamespace(
        identity={"fingerprint": "enc"}, initialize=AsyncMock(return_value={"fingerprint": "enc"})
    )
    client = SimpleNamespace(collection_exists=AsyncMock(return_value=True))
    retriever = Retriever(encoder, SimpleNamespace(_get_client=AsyncMock(return_value=client)))

    def point(index: Any, score: Any, article_id: Any = None) -> Any:
        doc = retriever.documents[index].model_dump(mode="json")
        doc.update(
            evidence_id=str(index),
            content_excerpt=doc["text"],
            corpus_fingerprint=retriever.fingerprint,
        )
        if article_id:
            doc["article_id"] = article_id
        return SimpleNamespace(payload=doc, score=score)

    client.query_points = AsyncMock(
        side_effect=[
            SimpleNamespace(points=[point(0, 0.6), point(1, 0.8), point(2, 0.99, "input")]),
            SimpleNamespace(points=[point(0, 0.7), point(1, 0.75)]),
        ]
    )
    pair = Pair(
        article_a=Article(text="first article", article_id="input"),
        article_b=Article(text="second article"),
        languages=["en"],
        sources=["Author"],
        context_budget=4096,
    )
    a = Encoded("first article", [], [], [1.0] + [0.0] * 1023, 2)
    b = Encoded("second article", [], [], a.pooled, 2)
    result = await retriever.retrieve(pair, a, b)
    assert result.status == "SUCCESS"
    assert [e.retrieval_score for e in result.evidence] == [0.8, 0.7]
    assert all(e.article_id != "input" for e in result.evidence)
    filters = client.query_points.call_args.kwargs["query_filter"].must
    assert {f.key for f in filters} == {"published_at", "encoder_fingerprint", "language", "source"}
    assert filters[0].range.lte == pair.as_of
    assert client.query_points.call_args.kwargs["limit"] == 50
    client.collection_exists.return_value = False
    assert (await retriever.retrieve(pair, a, b)).status == "EMPTY_CORPUS"


async def test_retrieval_unavailable_is_not_success() -> None:
    encoder = SimpleNamespace(initialize=AsyncMock(return_value={"fingerprint": "f"}))
    store = SimpleNamespace(_get_client=AsyncMock(side_effect=RuntimeError("private diagnostic")))
    result = await Retriever(encoder, store).retrieve(
        Pair(article_a=Article(text="a"), article_b=Article(text="b")), None, None
    )
    assert result.status == "UNAVAILABLE" and "private" not in result.model_dump_json()
