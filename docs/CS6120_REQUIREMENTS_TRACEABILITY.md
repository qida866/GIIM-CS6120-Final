# CS6120 final requirement verification - December 7

This supersedes the pending-annotation statements preserved in `cs6120-evidence/history/`. The [submission report](../deliverables/CS6120_FINAL_SUBMISSION/FINAL_PROJECT_REPORT.md) and dated [aggregate snapshot](cs6120-evidence/grading-evaluation-aggregate.json) are current evidence. Status is scoped to the observed check, not a guarantee of future availability.

| Requirement | Status | Evidence / limitation |
|---|---|---|
| End-to-end deployment | VERIFIED | Live public HTTPS -> FastAPI -> real encoder/Qdrant -> local Qwen; three example comparisons completed. |
| Interactive frontend accessible to professor | VERIFIED, HTTP plus owner-confirmed device check | Five pages return HTTPS 200 without credentials. The owner confirmed anonymous Overview and Event Lab access on another physical device. No new agent browser screenshot or second-device inference is claimed. |
| Self-hosted open foundation model | VERIFIED | Qwen3:4b Q4_K_M exact digest; no commercial fallback; public fixed-prompt generation succeeded. |
| Natural-language encoding | VERIFIED | Real BGE-M3 encode job completed; actual token/chunk/vector results retained privately. |
| Dense multilingual embeddings | VERIFIED | Existing BGE-M3 1,024D, December 6 full corpus scan, December 7 real query encoding. |
| Qdrant dense retrieval | VERIFIED | All three live RAG comparisons retrieved and cited actual evidence. |
| Retrieved evidence as LLM context | VERIFIED | Bounded attributed context, exact ID/quote validator; three live RAG outcomes. Valid references do not prove semantic truth. |
| Corpus >10,000 | VERIFIED | 14,887 PostgreSQL news rows after deployment; previous full scan 14,887 indexed articles / 15,317 valid vectors / 33 languages. |
| Clickable original citations | VERIFIED for implementation and representative URLs | Existing safe-link frontend tests pass; six validation input originals return HTTP 200. Prior browser-click evidence remains historical; no new browser click is claimed. |
| Verifiable model backend | VERIFIED | Anonymous controlled probe succeeds, sanitized status shows model/digest/settings and observed full GPU residency. Raw administration remains unavailable. |
| Human-annotated dataset | COMPLETE | Live ledger: 560/560 reviews, 500 finalized pairs, 497 approvals, three rejections, 60 double reviews, no pending/unresolved. |
| Fair RAG vs. non-RAG comparison | COMPLETE, with methodological limitations | All 368 pairs / 736 outcomes recorded by 2:48:51 PM; same frozen model/settings/pairs, 14 RAG failures retained. Transport/cooldown changed during recovery. Fixed order, undated evidence and residual translation overlap remain explicit confounds. |
| Reproducible methodology | VERIFIED with limits | Dataset/corpus/code/model fingerprints, quarantine, failed-result accounting, bounded serial HTTP runner and unchanged-config resume. Crash recovery deliberately requires investigation. |
| Public grading endpoint | VERIFIED at check time | New free Quick Tunnel, public no-cookie pages/APIs and real inference. Mac/connector/internet dependent; no uptime guarantee. |

## Additional acceptance checks

- Annotation ledger logical dump and account hashes match the pre-deployment backup.
- All four accounts sign in; owner and both reviewers can read their assigned work; viewer receives 403 on review work. No password/role was changed.
- PostgreSQL keeps the original named volume and 14,887 rows; backup restored in a network-isolated temporary container with nine tables. SQLite integrity is `ok`.
- Cross-origin session mutation returns 403. Anonymous private review and raw model/vector/admin paths are denied.
- 76 focused CS6120 tests, three submission privacy/provisional-label tests and six frontend tests pass. Fresh full backend attempt: 270 pass / five environment-dependent failures, not silently excluded or relabeled.
- Git history scan checked 733 unique blobs for known active values with no matches. Two pattern findings were independently verified to equal historical documentation hashes.
- The owner confirmed Overview and Event Lab access without login on another physical device; see `cs6120-evidence/independent-device-confirmation.json`. No Gradescope/Google Slides submission or grading result is claimed.
