"""事件实验契约、证据、数据泄漏及指标回归。"""

from typing import Any
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from src.event_lab.baseline import classify_score, fit
from src.event_lab.dataset import load_dataset
from src.event_lab.encoding import LabError, normalize, unit
from src.event_lab.metrics import summarize
from src.event_lab.retrieval import build_context, near_duplicate
from src.event_lab.schemas import Article, Pair, Evidence, Prediction, Retrieval
from src.event_lab.service import validate_citations


def item(**updates) -> Any:
    data = dict(
        evidence_id="e1",
        article_id="a1",
        title="Source",
        language="en",
        source="Author",
        published_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        source_url=None,
        retrieval_score=0.7,
        content_excerpt="A complete permitted factual excerpt.",
        rank=1,
    )
    return Evidence(**(data | updates))


@pytest.mark.parametrize(
    "data",
    [
        {"text": ""},
        {"text": "   "},
        {"text": "x" * 6001},
        {"text": "ok", "extra": "no"},
        {"text": "ok", "published_at": "2026-01-01T00:00:00"},
    ],
)
def test_article_rejects_invalid(data: Any) -> None:
    with pytest.raises(ValidationError):
        Article(**data)


@pytest.mark.parametrize("text", ["News report", "人工智能新闻", "ＡＢＣ　文本"])
def test_unicode_normalization(text: Any) -> None:
    assert normalize(text) == normalize(normalize(text))
    assert Article(text=text).text


@pytest.mark.parametrize(
    "vector", [[1, 0], [0] * 1024, [float("nan")] * 1024, [float("inf")] * 1024]
)
def test_bad_vectors(vector: Any) -> None:
    with pytest.raises(LabError):
        unit(vector)


def test_normalized_vector_cosine() -> None:
    v = unit([2] + [0] * 1023)
    assert np.dot(v, v) == pytest.approx(1)


@pytest.mark.parametrize(
    "changes",
    [
        {"top_k": 2},
        {"context_budget": 10000},
        {"inference_mode": "MAGIC"},
        {"as_of": "2026-01-01T00:00:00"},
    ],
)
def test_pair_bounds(changes: Any) -> None:
    with pytest.raises(ValidationError):
        Pair(article_a=Article(text="A"), article_b=Article(text="B"), **changes)


@pytest.mark.parametrize("label", ["SAME", "UNCERTAIN", "same_event", None])
def test_invalid_labels(label: Any) -> None:
    with pytest.raises(ValidationError):
        Prediction(prediction=label, explanation="x", uncertainty="x", citations=[])


@pytest.mark.parametrize(
    "citations",
    [
        [{"evidence_id": "invented", "quote": "Text"}],
        [{"evidence_id": "e1", "quote": "Unsupported claim"}],
        [{"evidence_id": "e1", "quote": "factual"}, {"evidence_id": "e1", "quote": "factual"}],
    ],
)
def test_citations_fail_closed(citations: Any) -> None:
    prediction = Prediction(
        prediction="SAME_EVENT",
        explanation="claim",
        uncertainty="not established",
        citations=citations,
    )
    with pytest.raises(LabError):
        validate_citations(prediction, Retrieval(status="SUCCESS", evidence=[item()]))


def test_valid_citation_not_semantic_verification() -> None:
    prediction = Prediction(
        prediction="SAME_EVENT",
        explanation="claim",
        uncertainty="not established",
        citations=[{"evidence_id": "e1", "quote": "factual excerpt"}],
    )
    validate_citations(prediction, Retrieval(status="SUCCESS", evidence=[item()]))


def test_context_budget_preserves_whole_attributed_items() -> None:
    items = [item(), item(evidence_id="e2", article_id="a2", content_excerpt="中文" * 500)]
    chosen, text = build_context(items, 600)
    assert (
        len(chosen) == 1
        and len(text.encode()) <= 600
        and json.loads(text)[0]["evidence_id"] == "e1"
    )
    assert build_context(items, 1)[0] == []


def test_duplicates() -> None:
    assert near_duplicate("Ａ short text", "A short text")
    assert not near_duplicate("Bridge collapse", "Satellite launch")


def test_dataset_split_leakage(tmp_path: Any) -> None:
    rows = [
        json.loads(entry)
        for entry in Path("evaluation/event_lab/pairs.jsonl").read_text().splitlines()
    ]
    source = tmp_path / "data.jsonl"
    for change, error in [
        ("chain", "event_chain_split_leakage"),
        ("article", "article_split_leakage"),
    ]:
        train = dict(rows[0])
        test = dict(rows[-1])
        if change == "chain":
            test["event_chain_ids"] = train["event_chain_ids"]
        else:
            test["article_a"] = train["article_a"]
        source.write_text("\n".join(json.dumps(r) for r in [train, test]))
        with pytest.raises(LabError, match=error):
            load_dataset(source)
    assert len(load_dataset(Path("evaluation/event_lab/pairs.jsonl"))[0]) == 15


def test_baseline_forbids_test_tuning() -> None:
    with pytest.raises(LabError):
        fit([{"split": "test", "label": "SAME_EVENT", "similarity": 0.9}], "enc", "data")
    rows = [
        {"split": "train", "label": label, "similarity": s}
        for label, s in [("UNRELATED_EVENT", 0.1), ("FOLLOW_UP_EVENT", 0.5), ("SAME_EVENT", 0.9)]
    ]
    fitted = fit(rows, "enc", "data")
    assert fitted["training_correct"] == 3
    assert classify_score(0.9, fitted["low"], fitted["high"]).value == "SAME_EVENT"


def test_failures_in_metric_denominator() -> None:
    rows = [
        {
            "label": "SAME_EVENT",
            "mode": "LLM_WITH_RAG",
            "result": {
                "status": "SUCCESS",
                "prediction": "SAME_EVENT",
                "retrieval_status": "SUCCESS",
                "timing": {"total_ms": 10},
            },
        },
        {
            "label": "SAME_EVENT",
            "mode": "LLM_WITH_RAG",
            "result": {"status": "ERROR", "error": "timeout"},
        },
    ]
    result = summarize(rows)
    assert result["accuracy"] == 0.5 and result["invalid_response_rate"] == 0.5
    assert result["confusion_matrix"]["SAME_EVENT"]["INVALID"] == 1
    assert result["retrieval_relevance_metrics"] is None
