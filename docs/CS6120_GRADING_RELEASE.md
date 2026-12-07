# December 7 grading release - deployed

**Anonymous grading deployment is active.** The approved 368-pair formal experiment completed at 2:48:51 PM Pacific, with all 736 predictions preserved, before the grading cutoff. The current [report/PDF and slide materials](../deliverables/CS6120_FINAL_SUBMISSION/) contain the completed dated measurements and retained failures. The [pre-deployment record](cs6120-evidence/history/GRADING_RELEASE_PRE_DEPLOYMENT.md) preserves earlier pending/blocked states.

Public grading site: https://accountability-trout-celebrate-moore.trycloudflare.com/cs6120

Source: https://github.com/qida866/GIIM-CS6120-Final (private). The original public GIIM repository/main are unchanged.

## What changed

The deployed API serves the reviewed anonymous allowlist, isolated public sessions, real examples and read-only formal result directory. Public Overview, Event Lab, Corpus, Evaluation and System Status work without login. Annotation/admin retain existing credentials and role checks. The progress card now distinguishes **560/560 tasks (100%)** from **497/500 approvals (99.4%)**, with three rejections and frozen 368/129 splits. Evaluation refreshes every 30 seconds on visible pages.

Only the API was recreated. PostgreSQL/Qdrant/native Ollama were left running. The full annotation ledger and account hashes are identical to the verified backup. PostgreSQL retains its named volume and 14,887 rows. Backup restoration was verified separately; no live restore or data deletion occurred.

## Real verification

Fresh credential-free HTTPS clients received 200 on all five pages and aggregate APIs. The fixed Qwen probe succeeded in about 1.86 seconds. Real BGE encoding and three paired Qwen comparisons completed. SAME_EVENT and UNRELATED_EVENT examples returned their approved classes in both modes. The FOLLOW_UP_EVENT example returned SAME_EVENT in both modes: this semantic failure remains documented, with no test-label-driven prompt adjustment.

Six original validation-example URLs returned 200. GPU status observed 100% reported model residency (5,001,361,489 bytes), consistent with the native Metal setup; it does not prove every operation runs on GPU. All four real accounts sign in with unchanged roles; reviewer/owner assigned-work routes return 200, viewer access returns 403. Anonymous private routes and cross-origin mutation remain denied.

Fresh visual browser verification is not complete: native Chrome use was interrupted while the owner was using it, and the browser connector reported a policy/attachment timeout. HTTP and live API checks do not substitute for browser rendering. The owner subsequently confirmed anonymous Overview and Event Lab access on another physical device. This is recorded separately from agent API checks and does not claim second-device inference. Earlier browser screenshots remain historical evidence.

## Tests and security

Latest focused CS6120 tests: 76 passed. Submission export/privacy tests: three passed. Frontend tests: six passed. Syntax/Ruff and private operator shell syntax checks pass. The fresh full backend attempt recorded 270 passes and five failures: three BGE integration tests lacked weights in the deliberately isolated offline container, and two DeepSeek integration tests lacked paid-provider credentials. Live deployed BGE/Qwen succeeded; those five tests are still accurately recorded as failed in their original environment.

Known active credentials were matched in memory against 733 historical blobs and the current publishable tree; zero matches. Two Gitleaks history findings were verified against the actual historical documentation content SHA-256 and are not credentials. Backups, runtime config, credentials, full raw reviewed data and weights remain outside Git. These scoped scans are not a universal security certification.

## Grading operation

The serial HTTP evaluator stops admitting work six minutes before 3:15 PM, preserving completed pairs and the live website. Do not change inference code/settings or labels mid-run. Its dashboard labels partial results and retains failures in denominators. See [the protocol and resume commands](CS6120_EVALUATION.md) and [safe operation/recovery](CS6120_GRADING_OPERATIONS.md).

The private Start/Stop/Resume grading commands are prepared and syntax-checked. The healthy website was not stopped to exercise their destructive branches. Mac sleep prevention is active for the grading window, but lid closure, network loss and future availability require operator attention. Do not use the older Desktop launcher, which selects an earlier deployment configuration.
