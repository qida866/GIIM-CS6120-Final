# GIIM CS6120 final delivery report

**Local delivery and formal evaluation: COMPLETE.** The anonymous website, completed review data, real inference and submission materials are ready for use. All 368 paired records / 736 predictions were saved by 2:48:51 PM Pacific on December 7, before the 3:15 PM cutoff. Manual course submission and access invitations remain outstanding. The owner confirmed anonymous Overview and Event Lab access on another physical device; no academic submission or grading outcome is claimed.

## 1. Website and source

- Public website: https://accountability-trout-celebrate-moore.trycloudflare.com/cs6120
- Private repository: https://github.com/qida866/GIIM-CS6120-Final
- Working branch: `feature/cs6120-grading-final`; intended private release branch: `main` via normal fast-forward push.
- Prior implementation commit: `34166beb23307e9f63d070af9c4483e95502fe57`. The final delivery message records the exact published commit; the commit containing this report is also directly visible in GitHub history.
- The original public `qida866/giim` and its main branch remain untouched.

## 2. Verified deployment and data

**VERIFIED:** Five pages and aggregate APIs return public HTTPS 200 without credentials; anonymous fixed-prompt Qwen inference, real encoding and all three validation comparisons completed. Annotation/admin remain authenticated. All four original accounts sign in with preserved roles. Reviewer/owner work routes return 200; viewer gets 403. Private review/internal routes reject anonymous access and cross-origin mutation is rejected.

**VERIFIED:** 14,887 PostgreSQL news rows after deployment. The previous exhaustive scan verified 14,887 indexed articles, 15,317 valid dense 1,024D vectors and 33 languages. Native Qwen3:4b Q4_K_M uses the frozen 16,384 context; runtime observed full reported GPU residency. Only the API was recreated; existing named database volumes persisted.

**COMPLETE:** 560/560 independent review assignments submitted; 500 pairs finalized; 497 approvals (99.4%), three rejections, 60 double-reviewed pairs, zero pending decisions and unresolved disagreements. Frozen approved split: 368 test, 129 validation. Task completion is 100%, not a claim that all pairs were approved.

## 3. Formal evaluation and observed errors

**Recovery, December 7:** an HTTPS polling timeout stopped the original runner after
81 pairs. The expired next job was documented and only its unrecorded pair rerun.
Authenticated persistent loopback execution resumed at 1:12 PM, with no inter-pair
cooldown and unchanged serving code, prompts, labels, retrieval and model settings.
The original 81 pairs and configuration remain byte-identical. The refreshed report
contains **368/368 pairs and 736/736 predictions**, with no duplicate or pending records.
See [diagnosis, measured throughput and latency limitations](docs/CS6120_EVALUATION_RECOVERY.md).

**COMPLETE:** The real paired run began December 7, 2026 at 12:06 PM Pacific and finished at 2:48:51 PM. Non-RAG accuracy is **84.51%** (Macro-F1 **0.7706**, zero failures); RAG accuracy is **79.62%** (Macro-F1 **0.7287**, 14 rejected citation outputs). Failures count as incorrect. RAG corrected 18 pairs but regressed 36; this experiment does not support an accuracy benefit from the tested retrieval configuration. Its exact dated counts, metrics, per-class scores, matrices, latency and paired cases are in [aggregate results](docs/cs6120-evidence/grading-evaluation-aggregate.json) and the [report](deliverables/CS6120_FINAL_SUBMISSION/FINAL_PROJECT_REPORT.md). The dashboard and published snapshot contain all frozen test pairs. This is a completed study on this dataset, not evidence of universal performance.

The runner uses the same fixed model/settings/test pairs, excludes ground-truth fields from model requests, durably records both modes including failures, and checks immutable code/data/model identities. Known target/near-duplicate retrieval exclusions and temporal checks remain; unknown dates and residual translations mean complete answer-leakage elimination is **not** established. Fixed mode order and shared-host load confound latency.

The SAME_EVENT and UNRELATED_EVENT validation examples returned their approved labels in both modes. The FOLLOW_UP_EVENT example returned SAME_EVENT in both modes. This semantic failure remains in the evidence. All six original input URLs returned HTTP 200, and citation ID/quote checks passed on the real RAG outputs.

The evaluator and bounded supervisor exited normally after completion. The checkpoint and transport history are preserved; no further test inference is needed. Do not run the older offline wrapper during grading because it stops the API.

## 4. Tests and security

| Check | Actual outcome |
|---|---|
| Fresh full backend suite | 270 passed, 5 failed |
| Failed embedding integration tests | Three: no model weights mounted in isolated offline lightweight test container |
| Failed external LLM integration tests | Two: DeepSeek credentials intentionally unset; no unauthorized paid calls |
| Focused earlier CS6120 suite | 76 passed |
| New submission export/privacy tests | 3 passed; also included in full backend count |
| Recovery runner + original runner + submission regressions | 30 passed at final report refresh; includes 11 recovery tests and completed-report wording coverage |
| Frontend tests | 6 passed |
| Syntax, changed-file Ruff, operator shell syntax | Passed |
| Source/history security | No known active credential matches; two pattern findings verified as documentation checksums |
| Backup restore | PostgreSQL restore PASS, 14,887 news rows / nine public tables; SQLite integrity `ok` |

No tests were deleted, weakened or relabeled as passing. Real deployed BGE/Qwen success is separate evidence from the isolated failures. Prior 175 Agent/MCP passes are historical; that suite was not rerun in this grading update. Current code preserves those components without dependency or architecture changes.

Known-active values were compared in memory with 733 historical blobs and the publishable working tree. Credentials, private runtime configuration, full reviewed data, databases/backups and model weights are excluded. Pattern scanning is scoped evidence, not a universal guarantee.

## 5. Backup and preservation

**VERIFIED:** The live annotation ledger's complete logical dump and existing account file match the pre-deployment copies. No account/password/role, assignment, vote, adjudication or rejected record was changed. PostgreSQL retains its existing persistent volume. The custom backup was restored only in a separate network-isolated temporary container, which was then removed.

Private backup directory on the owner's Mac: `GIIM-Private-Backups/grading-20261207T192037Z` under the owner's Codex Documents directory. The exact clickable local path is provided in the delivery message. It contains the verified PostgreSQL dump, consistent SQLite snapshot, account hash copy, restore evidence, previous/final Compose configuration, rollback commands, frozen-v3 dataset and complete private live outputs. These are outside the repository. Do not perform a live database restore without new owner approval.

## 6. Submission materials

- [Editable final report](deliverables/CS6120_FINAL_SUBMISSION/FINAL_PROJECT_REPORT.md)
- [Rendered final report PDF](deliverables/CS6120_FINAL_SUBMISSION/FINAL_PROJECT_REPORT.pdf)
- [Single 16:9 slide content and verified references](deliverables/CS6120_FINAL_SUBMISSION/ONE_SLIDE_CONTENT.md)
- [119-word one-minute script](deliverables/CS6120_FINAL_SUBMISSION/ONE_MINUTE_SCRIPT.md)
- [Professor click-by-click demonstration](deliverables/CS6120_FINAL_SUBMISSION/DEMO_GUIDE.md)
- [Safe startup, shutdown and recovery](docs/CS6120_GRADING_OPERATIONS.md)
- [Fourteen-requirement evidence matrix](docs/CS6120_REQUIREMENTS_TRACEABILITY.md)
- [Fresh-machine corpus/system reproduction](docs/CS6120_REPRODUCING.md)
- [Exact evaluation and report refresh commands](docs/CS6120_EVALUATION.md)

The PDF is visually rendered and checked; its source can be regenerated from a new sanitized snapshot. LDAPs remain blank and individual contributions are not invented. Older final-delivery folders are historical; use `CS6120_FINAL_SUBMISSION` for this submission.

## 7. Grading operation and remaining manual actions

**PREPARED:** New private one-click Start, Stop and Resume commands preserve the existing deployment/data; syntax checks passed. Recovery/shutdown paths were not exercised by interrupting the healthy website. The old Desktop launcher may select an earlier configuration and should not be used for this release.

**ACTIVE AT CHECK TIME:** Tunnel and Mac sleep prevention. Keep the Mac on power with its lid open, internet available, Docker/native Ollama and the connector running through 7 PM. Temporary endpoint availability during future hours is not guaranteed by a previous health check. Avoid unnecessary changes after 3:15 PM.

**OWNER-VERIFIED:** Anonymous Overview and Event Lab access on another physical device, as confirmed in this task. Browser control tools were unavailable/interrupted; no new agent screenshot or second-device inference is claimed.

**MANUAL ACTION REQUIRED:** Add the three real LDAPs and truthful contribution statement; insert slide content into the professor's shared Google Slides; submit required files to the course system. Private GitHub collaborators must be invited/accept separately if they lack access. No invitation, Gradescope upload, Google Slides edit or external grading was performed.

**COMPLETE:** Full formal outputs and the final report are preserved, including unfavorable outcomes, all 14 citation failures and the original 81-pair checkpoint. Review the completed report before manual course submission.
