"""人类裁决及独立标注一致性；无重叠数据时不生成系数。"""

from collections import Counter
from datetime import datetime, timezone
from itertools import combinations
import json

from .team_store import TeamStore, LABELS, vote_signature


def adjudicate(
    store: TeamStore,
    pair_id: str,
    owner: str,
    version: int,
    signature: str,
    label: str,
    notes: str,
    reject: bool = False,
) -> dict:
    if label not in LABELS - {"UNSURE"} or not notes.strip():
        raise ValueError("Adjudication requires a valid class and rationale")
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT * FROM pairs WHERE id=?", (pair_id,)).fetchone()
        if not old or old["version"] != version or old["state"] in {"approved", "rejected"}:
            raise ValueError("Final review version changed")
        assigned = {
            r[0] for r in db.execute("SELECT reviewer FROM assignments WHERE pair_id=?", (pair_id,))
        }
        reviews = [
            dict(r)
            for r in db.execute("SELECT * FROM votes WHERE pair_id=? ORDER BY reviewer", (pair_id,))
        ]
        if (
            not assigned
            or {r["reviewer"] for r in reviews if r["state"] == "submitted"} != assigned
            or vote_signature(reviews) != signature
        ):
            raise ValueError("Independent reviews incomplete or changed; reload")
        stamp = datetime.now(timezone.utc).isoformat()
        db.execute("INSERT INTO history VALUES (?,?,?)", (pair_id, version, json.dumps(dict(old))))
        db.execute(
            "INSERT INTO adjudications VALUES (?,?,?)",
            (
                pair_id,
                version + 1,
                json.dumps(
                    {
                        "reviews": reviews,
                        "adjudicator": owner,
                        "rationale": notes,
                        "label": label,
                        "rejected": reject,
                        "at": stamp,
                    }
                ),
            ),
        )
        db.execute(
            "UPDATE pairs SET state=?,label=?,notes=?,reviewer=?,reviewed_at=?,version=version+1 WHERE id=?",
            ("rejected" if reject else "approved", label, notes, owner, stamp, pair_id),
        )
    return {"status": "rejected" if reject else "approved", "version": version + 1}


def agreement(store: TeamStore) -> dict:
    with store.connect() as db:
        assignments = [dict(r) for r in db.execute("SELECT * FROM assignments")]
        votes = [dict(r) for r in db.execute("SELECT * FROM votes WHERE state='submitted'")]
        finalized = dict(db.execute("SELECT state,count(*) FROM pairs GROUP BY state"))
    users = sorted({r["reviewer"] for r in assignments})
    by_pair: dict[str, dict[str, str]] = {}
    for row in votes:
        by_pair.setdefault(row["pair_id"], {})[row["reviewer"]] = row["label"]
    comparisons = []
    for a, b in combinations(users, 2):
        pairs = [(v[a], v[b]) for v in by_pair.values() if a in v and b in v]
        usable = [(x, y) for x, y in pairs if "UNSURE" not in {x, y}]
        n = len(usable)
        observed = sum(x == y for x, y in usable) / n if n else None
        ca, cb = Counter(x for x, _ in usable), Counter(y for _, y in usable)
        expected = sum(ca[k] * cb[k] for k in LABELS) / (n * n) if n else None
        comparisons.append(
            {
                "reviewers": [a, b],
                "overlap_submitted": len(pairs),
                "usable": n,
                "unsure_excluded": len(pairs) - n,
                "agreement": observed,
                "cohen_kappa": (observed - expected) / (1 - expected)
                if n and expected < 1
                else None,
            }
        )
    return {
        "reviewers": {
            u: {
                "assigned": sum(r["reviewer"] == u for r in assignments),
                "submitted": sum(r["reviewer"] == u for r in votes),
            }
            for u in users
        },
        "finalized_states": finalized,
        "submitted_reviews": len(votes),
        "disagreements": sum(len(v) > 1 and len(set(v.values())) > 1 for v in by_pair.values()),
        "pairwise_agreement": comparisons,
        "note": "Only independently submitted human reviews. UNSURE excluded from three-class kappa; constant marginals make kappa undefined.",
    }
