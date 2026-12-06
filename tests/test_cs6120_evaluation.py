"""准确率、失败分母与 RAG 纠错/退化分类。"""

import json
from pathlib import Path
import pytest
from src.cs6120.evaluation import evaluation, measured


def row(pair: str, mode: str, prediction: str | None) -> dict:
    return {
        "pair_id": pair,
        "mode": mode,
        "label": "SAME_EVENT",
        "result": {
            "status": "SUCCESS" if prediction else "ERROR",
            "prediction": prediction,
            "timing": {"inference_ms": 100, "retrieval_ms": 20, "total_ms": 130},
        },
    }


def test_metrics_keep_failures_and_actual_latency() -> None:
    m = measured([row("a", "LLM_WITH_RAG", "SAME_EVENT"), row("b", "LLM_WITH_RAG", None)])
    assert m["accuracy"] == 0.5 and m["failed"] == 1 and m["completed"] == 1
    assert m["invalid_response_rate"] == 0.5 and m["macro_recall"] == pytest.approx(1 / 6)
    assert m["inference_ms"]["median"] == 100
    assert measured([])["accuracy"] is None


def test_recorded_comparison_and_duplicate_rejection(tmp_path: Path) -> None:
    (tmp_path / "evaluation_config.json").write_text(
        json.dumps({"configuration": {"expected_predictions": 6}})
    )
    rows = [
        row("a", "LLM_WITHOUT_RAG", None),
        row("a", "LLM_WITH_RAG", "SAME_EVENT"),
        row("b", "LLM_WITHOUT_RAG", "SAME_EVENT"),
        row("b", "LLM_WITH_RAG", "FOLLOW_UP_EVENT"),
    ]
    p = tmp_path / "predictions.json"
    p.write_text(json.dumps(rows))
    result = evaluation(tmp_path)
    assert result["not_recorded"] == 2
    assert [r["category"] for r in result["paired_cases"]] == ["rag_correction", "rag_regression"]
    p.write_text(json.dumps(rows + rows[:1]))
    with pytest.raises(ValueError, match="Duplicate"):
        evaluation(tmp_path)


def test_measured_download_contains_actual_metrics() -> None:
    from src.cs6120.exports import measured_export

    metrics = {
        "count": 2,
        "completed": 1,
        "failed": 1,
        "accuracy": 0.5,
        "macro_f1": 0.2,
        "macro_precision": 0.3,
        "macro_recall": 0.4,
        "invalid_response_rate": 0.5,
        "inference_ms": {"mean": 12, "median": 12},
        "retrieval_ms": {"mean": 4},
    }
    data = {"modes": {"LLM_WITH_RAG": metrics}, "distinct_pairs": 2}
    csv = measured_export(data, "csv")
    assert b"LLM_WITH_RAG,2,1,1,0.5" in csv.body
    assert "attachment" in csv.headers["content-disposition"]
    assert json.loads(measured_export(data, "json").body) == data
