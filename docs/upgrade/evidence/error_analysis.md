# Actual error analysis

Synthetic smoke data only; no research accuracy claim.
- bridge-SAME_EVENT / EMBEDDING_BASELINE: expected SAME_EVENT, obtained UNRELATED_EVENT; error None
- bridge-FOLLOW_UP_EVENT / EMBEDDING_BASELINE: expected FOLLOW_UP_EVENT, obtained UNRELATED_EVENT; error None
- bridge-FOLLOW_UP_EVENT / LLM_WITH_RAG: expected FOLLOW_UP_EVENT, obtained SAME_EVENT; error None
- satellite-FOLLOW_UP_EVENT / LLM_WITHOUT_RAG: expected FOLLOW_UP_EVENT, obtained SAME_EVENT; error None
- satellite-FOLLOW_UP_EVENT / LLM_WITH_RAG: expected FOLLOW_UP_EVENT, obtained SAME_EVENT; error None

Paired changes: 1; improvements: 0; regressions: 1. Failures remain in denominators.
