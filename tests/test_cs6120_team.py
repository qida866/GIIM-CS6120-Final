"""盲审、分配、并发、人工裁决及一致性的回归。"""

from pathlib import Path
import pytest
from src.cs6120.team_store import TeamStore
from src.cs6120.team_adjudication import adjudicate, agreement


def prepared(tmp_path: Path) -> TeamStore:
    store = TeamStore(tmp_path / "review.sqlite3")
    store.import_rows(
        [
            {
                "pair_id": f"p{i}",
                "article_a": {"title": "A"},
                "article_b": {"title": "B"},
                "source_urls": ["https://example.org/a", "https://example.org/b"],
                "suggested_label": "SAME_EVENT",
                "suggestion_reason": "AI suggestion",
                "split": "test",
            }
            for i in range(6)
        ]
    )
    store.assign(["a", "b", "c"], overlap=6)
    return store


def test_assignments_are_balanced_and_immutable(tmp_path: Path) -> None:
    store = prepared(tmp_path)
    assert store.assign(["a", "b", "c"], 6)["workloads"] == {"a": 4, "b": 4, "c": 4}
    with pytest.raises(ValueError, match="frozen"):
        store.assign(["a", "b", "other"], 6)
    assert store.listing("all", 0, 0)["counts"] == {"pending": 6}


def test_blind_votes_save_resume_and_conflict(tmp_path: Path) -> None:
    store = prepared(tmp_path)
    row = store.assigned("a")["rows"][0]
    assert "suggested_label" not in row["candidate"] and row["label"] == "UNSURE"
    pair = row["candidate"]["pair_id"]
    store.vote(pair, "a", 0, "FOLLOW_UP_EVENT", "action differs", "draft")
    assert store.assigned("a")["rows"][0]["notes"] == "action differs"
    with pytest.raises(ValueError, match="version"):
        store.vote(pair, "a", 0, "SAME_EVENT", "", "submitted")
    with pytest.raises(PermissionError):
        store.vote(pair, "outsider", 0, "SAME_EVENT", "", "submitted")
    store.vote(pair, "a", 1, "FOLLOW_UP_EVENT", "action differs", "submitted")
    assert store.approved() == []
    assert store.assigned("a")["progress"]["submitted"] == 1


def test_adjudication_requires_all_reviews_and_current_signature(tmp_path: Path) -> None:
    store = prepared(tmp_path)
    with store.connect() as db:
        assigned = [r[0] for r in db.execute("SELECT reviewer FROM assignments WHERE pair_id='p0'")]
    store.vote("p0", assigned[0], 0, "SAME_EVENT", "first", "submitted")
    assert store.adjudication_queue() == []
    store.vote("p0", assigned[1], 0, "FOLLOW_UP_EVENT", "second", "submitted")
    queue = store.adjudication_queue()[0]
    assert agreement(store)["disagreements"] == 1
    with pytest.raises(ValueError):
        adjudicate(store, "p0", "owner", 0, "stale", "FOLLOW_UP_EVENT", "distinct actions")
    assert store.listing("all", 0, 0)["counts"] == {"pending": 6}
    adjudicate(store, "p0", "owner", 0, queue["signature"], "FOLLOW_UP_EVENT", "distinct actions")
    assert store.listing("all", 0, 0)["counts"] == {"approved": 1, "pending": 5}
    with pytest.raises(ValueError, match="frozen"):
        store.vote("p0", assigned[0], 1, "SAME_EVENT", "edited", "submitted")


def test_agreement_missing_and_unsure_not_fabricated(tmp_path: Path) -> None:
    store = prepared(tmp_path)
    assert all(x["cohen_kappa"] is None for x in agreement(store)["pairwise_agreement"])
    with store.connect() as db:
        assigned = [r[0] for r in db.execute("SELECT reviewer FROM assignments WHERE pair_id='p0'")]
    for reviewer in assigned:
        store.vote("p0", reviewer, 0, "UNSURE", "cannot read source", "submitted")
    stats = agreement(store)
    assert sum(x["unsure_excluded"] for x in stats["pairwise_agreement"]) == 1
    assert all(x["cohen_kappa"] is None for x in stats["pairwise_agreement"])


def test_submitted_review_cannot_be_revised_after_seeing_adjudication(tmp_path: Path) -> None:
    store = prepared(tmp_path)
    pair = store.assigned("a")["rows"][0]["candidate"]["pair_id"]
    store.vote(pair, "a", 0, "SAME_EVENT", "independent", "submitted")
    with pytest.raises(ValueError, match="Submitted independent review is frozen"):
        store.vote(pair, "a", 1, "FOLLOW_UP_EVENT", "after discussion", "submitted")


def test_pairwise_kappa_uses_independent_marginals(tmp_path: Path) -> None:
    store = prepared(tmp_path)
    with store.connect() as db:
        shared = [
            r[0]
            for r in db.execute(
                "SELECT pair_id FROM assignments WHERE reviewer IN ('a','b') GROUP BY pair_id HAVING count(*)=2 ORDER BY pair_id"
            )
        ]
    assert len(shared) == 2
    for i, pair in enumerate(shared):
        store.vote(pair, "a", 0, "SAME_EVENT" if i == 0 else "FOLLOW_UP_EVENT", "", "submitted")
        store.vote(pair, "b", 0, "SAME_EVENT", "", "submitted")
    measured = next(
        r for r in agreement(store)["pairwise_agreement"] if r["reviewers"] == ["a", "b"]
    )
    assert measured["usable"] == 2 and measured["agreement"] == 0.5
    assert measured["cohen_kappa"] == 0.0
