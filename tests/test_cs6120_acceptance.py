"""验收门禁不伪造人工标注；冻结与恢复拒绝数据漂移。"""

import json
from pathlib import Path

import pytest

from scripts.cs6120_acceptance import freeze, readiness
from scripts.cs6120_benchmark import validate
from src.cs6120.review_store import ReviewStore


def ledger(tmp_path: Path) -> tuple[ReviewStore, Path]:
    store = ReviewStore(tmp_path / "reviews.sqlite3")
    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text(json.dumps({"article_id": "a0"}) + "\n")
    for i, label in enumerate(("SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT")):
        store.import_rows(
            [
                {
                    "pair_id": str(i),
                    "split": "validation" if i == 0 else "test",
                    "event_chain_ids": [str(i)],
                    "as_of": "2023-12-31T23:59:59Z",
                    "article_a": {
                        "article_id": f"a{i}",
                        "text": ["A volcanic island", "An astronaut returning", "A city festival"][
                            i
                        ],
                        "language": "en",
                    },
                    "article_b": {
                        "article_id": f"b{i}",
                        "text": ["火山岛喷发", "宇航员返回地球", "音乐节开幕"][i],
                        "language": "zh",
                    },
                    "source_urls": [],
                    "suggested_label": label,
                }
            ]
        )
    return store, corpus


def test_gate_never_approves_candidates(tmp_path: Path) -> None:
    store, corpus = ledger(tmp_path)
    before = store.listing("all", 0, 20)
    result = freeze(store.path, corpus, tmp_path / "frozen", 3, 3)
    assert result["status"] == "BLOCKED"
    assert "human_review_incomplete" in result["blockers"]
    assert not (tmp_path / "frozen").exists()
    assert store.listing("all", 0, 20) == before


def test_freeze_and_resume_are_immutable(tmp_path: Path) -> None:
    store, corpus = ledger(tmp_path)
    for i, label in enumerate(("SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT")):
        store.save(str(i), 0, label, "approved", "Synthetic test only", "test-reviewer")
    output = tmp_path / "frozen"
    result = freeze(store.path, corpus, output, 3, 3)
    assert result["status"] == "READY"
    assert freeze(store.path, corpus, output, 3, 3) == result
    store.save("0", 1, "SAME_EVENT", "needs_review", "Later correction", "test-reviewer")
    assert readiness(store, 3, 3)["status"] == "BLOCKED"
    assert freeze(store.path, corpus, output, 3, 3) == result
    (output / "reviewed.jsonl").write_text("changed")
    with pytest.raises(ValueError, match="dataset changed"):
        freeze(store.path, corpus, output, 3, 3)


def test_benchmark_keeps_production_citation_validation() -> None:
    answer = {
        "prediction": "SAME_EVENT",
        "explanation": "Reports match",
        "uncertainty": "Dates unknown",
        "citations": [{"evidence_id": "one", "quote": "exact"}],
    }
    evidence = [{"evidence_id": "one", "content_excerpt": "An exact quote"}]
    assert validate(json.dumps(answer), evidence)["prediction"] == "SAME_EVENT"
    answer["citations"][0]["quote"] = "invented"
    with pytest.raises(RuntimeError, match="unsupported_citation_quote"):
        validate(json.dumps(answer), evidence)
    answer["citations"][0]["evidence_id"] = "fabricated"
    with pytest.raises(RuntimeError, match="unsupported_or_duplicate_citation"):
        validate(json.dumps(answer), evidence)


def test_freeze_reports_post_quarantine_split_counts(tmp_path, monkeypatch):
    import scripts.cs6120_reviewed as reviewed

    store, corpus = ledger(tmp_path)
    for i, label in enumerate(("SAME_EVENT", "FOLLOW_UP_EVENT", "UNRELATED_EVENT")):
        store.save(str(i), 0, label, "approved", "Synthetic test only", "test-reviewer")

    def quarantine(rows):
        return [dict(r, split="validation") if r["pair_id"] == "1" else r for r in rows], {
            "development_pairs": ["1"]
        }

    monkeypatch.setattr(reviewed, "quarantine", quarantine)
    result = freeze(store.path, corpus, tmp_path / "frozen", 3, 3)
    assert result["source_splits"] == {"validation": 1, "test": 2}
    assert result["splits"] == {"validation": 2, "test": 1}
