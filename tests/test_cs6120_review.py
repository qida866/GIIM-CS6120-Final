"""人工复核持久化、版本冲突和数据泄漏边界。"""

import json
from pathlib import Path
import pytest
from src.cs6120.review_store import ReviewStore
from src.event_lab.dataset import load_dataset
from src.event_lab.schemas import Label


def candidate() -> dict:
    return {
        "pair_id": "pair-1",
        "article_a": {"article_id": "one", "text": "English article", "language": "en"},
        "article_b": {"article_id": "two", "text": "中文报道", "language": "zh"},
        "event_chain_ids": ["chain"],
        "split": "test",
        "as_of": "2023-12-31T23:59:59Z",
        "source_urls": ["https://en.wikinews.org/wiki/A", "https://zh.wikinews.org/wiki/B"],
        "annotation_source": "automatic_candidate",
        "suggested_label": "SAME_EVENT",
    }


def test_review_resume_export_conflict_and_immutable_candidates(tmp_path: Path) -> None:
    path = tmp_path / "review.sqlite3"
    store = ReviewStore(path)
    row = candidate()
    assert store.import_rows([row]) == 1
    assert store.import_rows([row]) == 0
    assert store.approved() == []
    saved = store.save(
        "pair-1", 0, "FOLLOW_UP_EVENT", "approved", "Temporal development", "teammate"
    )
    assert saved["version"] == 1
    restored = ReviewStore(path)
    assert restored.approved()[0]["annotation_source"] == "human_reviewed"
    assert restored.approved()[0]["label"] == "FOLLOW_UP_EVENT"
    with pytest.raises(ValueError, match="version conflict"):
        restored.save("pair-1", 0, "SAME_EVENT", "approved", "", "other")
    with pytest.raises(ValueError, match="Candidate changed"):
        restored.import_rows([{**row, "suggested_label": "UNRELATED_EVENT"}])
    assert restored.approved()[0]["reviewer"] == "teammate"
    restored.save("pair-1", 1, "SAME_EVENT", "needs_review", "", "teammate")
    assert restored.approved() == []
    with restored.connect() as db:
        assert db.execute("SELECT count(*) FROM history").fetchone()[0] == 2


def test_unreviewed_labels_cannot_be_evaluated(tmp_path: Path) -> None:
    row = candidate()
    row = {k: v for k, v in row.items() if k not in {"source_urls", "suggested_label"}}
    row.update(label="SAME_EVENT", provenance="Generated candidate, no human review")
    path = tmp_path / "data.jsonl"
    path.write_text(json.dumps(row) + "\n")
    with pytest.raises(RuntimeError, match="unreviewed_candidates"):
        load_dataset(path)
    assert Label("UNRELATED_EVENTS") == Label.UNRELATED_EVENT


def test_reviewed_export_checks_human_provenance_and_overlap(tmp_path: Path) -> None:
    from scripts.cs6120_reviewed import convert

    store = ReviewStore(tmp_path / "review.sqlite3")
    store.import_rows([candidate()])
    store.save("pair-1", 0, "SAME_EVENT", "approved", "Checked originals", "reviewer")
    source = tmp_path / "approved.json"
    source.write_text(json.dumps({"pairs": store.approved()}))
    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text(json.dumps({"article_id": "one"}) + "\n")
    report = convert(source, tmp_path / "eval.jsonl", corpus)
    assert report["pairs"] == 1 and report["input_articles_in_retrieval_corpus"] == 1
    rows, _ = load_dataset(tmp_path / "eval.jsonl")
    assert rows[0].annotation_source == "human_reviewed"
    bad = store.approved()
    bad[0]["annotation_source"] = "automatic_candidate"
    source.write_text(json.dumps({"pairs": bad}))
    with pytest.raises(ValueError, match="human-reviewed"):
        convert(source, tmp_path / "bad.jsonl", corpus)
