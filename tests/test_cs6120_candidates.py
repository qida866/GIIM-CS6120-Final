"""候选排序不能把单个通用数字词当成后续事件依据。"""

from src.cs6120.candidate_matching import followup_candidates


def test_followup_requires_specific_overlap_and_forward_dates() -> None:
    docs = {
        "a": {"title": "Nineteen activists killed in Gaza convoy", "published_at": "2010-06-01"},
        "b": {"title": "Nineteen people killed in Arkansas flood", "published_at": "2010-06-02"},
        "c": {"title": "Gaza convoy investigation begins", "published_at": "2010-06-04"},
        "d": {"title": "Gaza convoy investigation concludes", "published_at": "2011-06-04"},
    }
    assert followup_candidates(docs, set()) == [("a", "c")]
    assert followup_candidates(docs, {"c"}) == []
