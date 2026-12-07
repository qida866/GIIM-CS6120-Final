# Final professor acceptance checklist

> December 7 update: all 560 reviews are submitted; 497 pairs are approved and 3 rejected, with no unresolved disagreements. The new grading release is implemented but awaits deployment approval; formal evaluation has not started. See [current verification and execution gate](CS6120_GRADING_RELEASE.md). Earlier results below are historical.

Verified December 5, 2026 local time / December 6 UTC. **READY FOR TEAM REVIEW; not full professor acceptance.** Tests below distinguish real services from isolated regression fixtures. The current tunnel availability is recorded in the delivery access sheet; a successful historical HTTPS test does not guarantee the current URL is live.

| # | Requirement | Status | Actual procedure and observed evidence | Remaining action |
|---|---|---|---|---|
| 1 | ≥10k retrieval corpus | PASS | Full PostgreSQL/Qdrant scan: 14,887 distinct indexed real articles, 15,317 valid vectors, 33 languages, 100% coverage. `corpus-final-indexed.json`. | Keep corpus/version frozen for compared runs. |
| 2 | Natural language encoding | PASS | Actual BGE-M3 indexing and bilingual queries; browser shows 1024D, input token/chunk counts and cosine similarity. | No claim of trained/new encoder. |
| 3 | Non-RAG inference | PASS for execution | Six final development predictions via actual native Qwen, all structurally valid. Discovery remains semantically wrong. | Measure correctness with human labels. |
| 4 | RAG inference | PASS for execution | Six actual BGE/Qdrant/Qwen predictions; bounded evidence, ID/quote checks, no commercial fallback. | Semantic correctness is not guaranteed. |
| 5 | Original citations | PASS, representative | HTTPS browser click opened the actual English Wikinews final-landing article in a new tab; title/date/source visible. Screenshot retained. | Not all 14,887 URLs were availability-tested. |
| 6 | External frontend | PASS for recorded live verification | Actual HTTPS login, all public-view pages/APIs, comparison and model probe; `final-external-verification.json` and screenshots. | Check active URL after tunnel restart; temporary service can rate-limit provisioning. |
| 7 | Separate laptop/device | BLOCKED | Host browser/network-path checks are not another physical device. | Teammate/professor must sign in from another laptop/network, run comparison/probe and report outcome/time. |
| 8 | Self-hosted backend | PASS | Protected Karl account probe generated real bilingual output, tokens and digest; external recorded probe 0.913 s, browser probe 0.311 s. | Keep native service running. |
| 9 | GPU acceleration | PASS | Actual `/api/ps` reports GPU_RESIDENT, full reported residency and context 16,384; prior native logs identify Metal. | Host load can affect latency. |
| 10 | Annotation workflow | PASS for mechanisms/accounts | Individual live logins and assigned progress; real SQLite/ASGI regression tests save/resume isolated synthetic votes, enforce roles, blinding, versions and adjudication. Real ledger retains 500 pending / 0 approvals. | Humans must perform actual review; tests are not annotations. |
| 11 | Formal reviewed evaluation | BLOCKED | Actual readiness command returned missing reviews/classes/splits; zero human approvals. Frozen protocol, quarantine, resume and metrics tested. | Independently review/adjudicate, then run the frozen paired study. |
| 12 | Security | PASS for checked boundaries | Anonymous APIs 401, Karl annotation 403, internal routes 404 after login, cross-origin writes 403, secure cookie flags, loopback-only origin, scoped source/history credential scan. | Not a comprehensive penetration-test certification. |
| 13 | One-click startup | PASS | Actual local/external Desktop launchers executed; local databases/model/GPU checked. Stop launcher closed external origin (530 afterward), restored local health 200, preserved data. | Fresh Metal startup must occur in normal macOS user session; keep Mac awake. |
| 14 | Regression | PASS | 243 backend + 175 Agent/MCP + 4 frontend = 422 passed; 0 final failures. Original GIIM API/PostgreSQL remain healthy, Qdrant running. | Two paid-provider tests deliberately deselected. |

## Evidence index

- Full corpus: `cs6120-evidence/corpus-final-indexed.json`.
- Frozen protocol and development exclusions: `cs6120-evidence/frozen-protocol.json`, `development-quarantine.json`.
- Previous and final real outputs: `browser-metal-comparisons.json`, `development-v2-failures.json`, `development-v3-comparisons.json`.
- HTTPS tests: `final-external-verification.json`, `final-external-comparison.json`, `final-external-model-probe.json`, `final-stop-verification.json`.
- UI proof: `cs6120-evidence/final-screenshots/`.
- Security: `final-security-review.json`; original-stack status: `original-stack-final.json`.
- Exact commands and regression scope: [verification report](CS6120_FINAL_VERIFICATION.md).

No human annotations, final formal scores, private-repository push or independent-device success are fabricated. Classification errors remain research limitations even when execution passes.
