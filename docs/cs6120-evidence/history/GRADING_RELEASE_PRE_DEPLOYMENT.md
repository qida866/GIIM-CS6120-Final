# December 7 grading release — implementation and deployment gate

Status: implemented in an isolated feature checkout; **not yet deployed**, full formal evaluation **not started**, no new GitHub push. Production remains on its prior authenticated version. This report supersedes earlier “annotation pending” statements; historical reports remain preserved.

## Verified data and preservation

The annotation system is a SQLite ledger; PostgreSQL stores news. The December 7 transaction-consistent snapshot contains 500 unique pairs, 560 assigned and submitted independent reviews, 497 human-approved pairs, 3 rejected pairs, 60 double-reviewed pairs, zero pending decisions and zero unresolved disagreements. Finalization is 100%; approval is 99.4%. It would be false to display “500/500 human-approved.” Individual completion details are retained privately.

PostgreSQL uses its existing named persistent volume. Its custom-format backup was restored successfully in a network-isolated temporary PostgreSQL container: 14,887 news rows and nine public tables. SQLite integrity_check returned ok. No production database/volume was reset, reseeded or replaced. Account hashes/roles and the original deployment configuration were backed up separately; no password was changed. The backup inventory and exact local paths are delivered privately to the operator, outside this repository.

Live Qdrant collection metadata reports 15,317 points. The prior full scan (December 6) verified 15,317 valid dense 1,024D vectors, 14,887 unique indexed articles, 33 languages and 100% manifest coverage. Today's metadata check is not represented as a new exhaustive vector scan. Corpus pages retain the full-scan timestamp; annotation aggregates are queried live every 30 seconds on visible pages.

## Implemented public boundary

Enable both `CS6120_PUBLIC_DEMO=1` and `CS6120_ANONYMOUS_DEMO=1` to activate the explicit anonymous capability allowlist. Defaults retain existing login behavior. Public routes include the five grading pages, aggregate progress/corpus/evaluation, sanitized model status, bounded encoding/retrieval/comparison and the fixed model probe. Optional Sign In remains visible. Annotation, independent votes, adjudication and administration remain authenticated with their existing roles.

Anonymous jobs are owned by separate opaque, one-hour Secure/HttpOnly/SameSite=Strict sessions. Another anonymous visitor cannot retrieve a job by knowing its UUID. Authenticated sessions use a separate capacity pool. Existing backend origin checks, JSON-only mutations, one inference at a time, no hidden queue, six inference submissions/minute shared globally, request quotas, result expiration and model output limits remain. The outer middleware retains its 32 KiB body limit and now enforces a ten-second body-read deadline. Individual article text is bounded by the existing schema; analysis execution is bounded to 300 seconds. Shared quotas favor safety, but a busy visitor can temporarily block others; this is a single-machine classroom demo, not a multi-tenant production service.

No raw model/database port is published. Aggregate progress exposes no reviewer identities, notes, individual votes or account records. Public model status exposes model fingerprints/settings and service availability, not internal URLs. Public evaluation provenance uses an allowlist.

## Formal study protocol and resumability

An approved-only frozen dataset passed the existing exact leakage validator: 497 rows, **368 test / 129 validation**. Eight previously exposed development pairs are quarantined from held-out testing. Three real human-approved validation examples (one per relationship class) are prepared for the example selector. The selector supplies inputs only; actual model predictions are computed on demand.

The new `scripts/cs6120_grading_evaluate.py` runs serial comparison jobs through the live API's shared gate. It never stops the API or launches another model process. Its default is a network-free dry run. Execution requires the explicit `--execute-approved-evaluation` flag and operator approval. The separate legacy `cs6120_evaluate_when_ready.sh` stops the API and must **not** be used during grading preparation.

Fixed settings: Qwen3-4B Q4_K_M, exact serving digest, context 16,384, temperature 0, seed 42, output cap 1,024, batch 64, keep-alive 300 seconds, top-k 3, context budget 2,048 bytes. Non-RAG and RAG use identical model/generation settings. The runner records model, server implementation/corpus hashes, runner hash and configuration; configuration drift stops resume. Ground truth, reviewer notes and event-chain labels are excluded from requests. Original target IDs and near-duplicate texts are excluded by existing retrieval checks. Timestamp filters apply; unknown-date retrieval is explicitly enabled because much of this historical corpus lacks parsed dates.

Results are appended/fsynced in complete mode pairs and retained even when invalid or failed. Normal pauses resume without repeating completed pairs. A process crash with an in-flight job or partial append stops safely for operator investigation instead of silently resubmitting a possibly running job. A local `STOP` file prevents the next pair; a configured wall-clock deadline reserves six minutes for the maximum active job. On API busy/rate-limit, the runner exits with remaining work pending, prioritizing public use. It does not guarantee preemptive priority over a job already executing.

For reproduction after freezing the approved export using `python -m scripts.cs6120_acceptance freeze --help`, use:

```sh
python3 scripts/cs6120_grading_evaluate.py \
  --frozen "$PRIVATE_FROZEN" --output "$PRIVATE_RESULTS" \
  --url "$HTTPS_ORIGIN" --credential-file "$PRIVATE_OWNER_CREDENTIAL_FILE" \
  --stop-at '2026-12-07T15:15:00-08:00' --cooldown 10
```

This prints the plan only. After approval, add `--execute-approved-evaluation`; optional `--max-pairs 3` bounds a first checkpoint. Keep the same output directory and configuration when resuming. Credentials are read into memory from a private file with `Username:` and `Password:` fields; never paste values into commands, logs or Git. `CS6120_FORMAL_EVALUATION_DIR` points the API to the private result directory. Preserve `CS6120_EVALUATION_DIR` for separately labeled historical results.

The frozen manifest now distinguishes source split counts from the actual post-quarantine split counts; previous frozen evidence remains preserved. The new safe character-overlap upper bound accelerates frozen split validation. Every potential near-duplicate still passes the original exact SequenceMatcher/substring predicate. Cross-split event-chain constraints are unchanged; regression cases cover equality, normalization, threshold edges, substrings, multilingual text and unrelated strings.

## Runtime and resource estimate (not a measured full-study result)

The six previous development comparisons took approximately 12–22 seconds per pair when adding the two reported total times. With ten-second cooldowns, HTTP polling and per-pair configuration checks, 368 comparisons / 736 predictions are expected to require roughly **3–4 hours**, with substantial uncertainty for longer multilingual inputs and failures. A 300-second job timeout makes a worst-case completion estimate much longer. No claim of guaranteed completion before 4 PM is justified.

The runner itself is a small HTTP client. BGE-M3 uses the existing API's CPU/memory and Qwen uses the existing native Metal process; no second model copy is required. A prior 8K-context runtime recorded about 3.76 GB model residency; current 16K context can consume more, and BGE loading creates additional transient memory pressure. PostgreSQL work is read-only status access; Qdrant searches share the existing index. CPU/GPU load and latency depend on public traffic. The current status check found the model installed but idle/unloaded; GPU residency must be re-observed during real inference. No hardware saturation or new full-run resource measurements are claimed.

Start only after approval and stop by **3:15 PM Pacific**, leaving 45 minutes for final demo verification. The scheduler stops admitting new pairs six minutes earlier. If approval is late or measurements are slower, preserve clearly labeled partial results and the working website. Keep historical smoke results separate; do not tune prompts against held-out answers.

## Verification performed

- 139 CS6120 / Event Lab / Ollama regression tests passed, including public/private separation, job-owner isolation, quotas, oversized/slow bodies, exact split-leakage behavior, ground-truth exclusion and paired failed-result accounting.
- Final full backend attempt: 266 passed, five failed due to missing external prerequisites. Three BGE integration tests lacked mounted model weights in the deliberately lightweight isolated test container; two paid DeepSeek tests had credentials deliberately unset. Tests were not removed or weakened. The final attempt includes the slow-body deadline and HTTP evaluator checkpoint/configuration-drift tests.
- Five frontend Node tests passed; JavaScript syntax checks and changed-Python Ruff checks passed. Compose deployment/rollback configuration validation passed.
- Read-only isolated preview: five public pages and progress/corpus/status/examples/evaluation APIs returned HTTP 200 with no credentials; private review access rejected. Aggregate counts match the backed-up ledger.
- Browser visual verification is pending: the desktop browser tool reports a network-policy incompatibility; an isolated headless Chrome attempt aborted in this restricted session. This is not recorded as a browser pass.
- All four existing private credential files authenticated successfully in the isolated preview, preserving owner/reviewer/reviewer/viewer roles; the account-file checksum is unchanged.
- Source security scan found no active secret: its single finding was verified against the content SHA-256 of an existing documentation file in the delivery manifest.
- Final preservation check: the entire live annotation ledger logically matches its transaction-consistent backup, and production API StartedAt is unchanged. Local health returned HTTP 200. Saved external hostname: NXDOMAIN, with no running connector; external recovery remains blocked on approval.
- Remote verification confirmed private course main still at the published commit below; today's update has not been pushed.
- No new real inference, external anonymous access, or formal metrics are claimed before approved deployment. Original citation URLs are preserved/sanitized; individual publisher accessibility must be verified during the live demo.

## Deployment and rollback

Private executable scripts have been prepared and Compose-validated against the actual running service. Deployment adds a final override selecting the isolated source/frontend, anonymous flag, validation example file and separate formal-output directory. It recreates **only the API**, with `up -d --no-deps --no-build api`; PostgreSQL, Qdrant, Ollama and their data remain untouched. The same loopback port is preserved, with a brief API outage. The final external check found no running cloudflared process and authoritative DNS NXDOMAIN for the saved hostname. Its temporary URL is no longer active; restoring external access requires a new free Quick Tunnel and likely a new URL. After approval, start only a connector to loopback 18005, record its HTTPS origin, set that origin in the final grading override and evaluation command, then deploy. Do not use the old external launcher: its protection checks expect mandatory login and its stale lock needs archival, not deletion. In-memory sessions/jobs do not survive this restart: existing users sign in again with unchanged credentials. Wait for any active analysis to finish before execution.

Rollback runs the original exact Compose files with `up -d --no-deps --no-build api`, restoring the old source mounts and auth configuration. Do not restore the database merely to roll back frontend/API code; doing so could lose later annotations. Database restoration is an emergency procedure requiring separate approval. No `down -v`, volume removal or reseeding commands are part of this process.

The isolated preview has been stopped to release memory. After approval: recover the free tunnel, configure its exact new origin, activate the override, verify health and no-cookie public access over HTTPS, compare aggregate counts, exercise real encoding/retrieval/Qwen/citations, verify protected endpoints remain inaccessible, and check account hashes/annotation counts unchanged. If unavailable, run the prepared rollback script. New evidence must be appended to this report, not substituted for older failures.

## Startup, shutdown and source delivery

During grading, leave Docker, native Ollama, the tunnel launcher Terminal and the Mac awake. Do not run the older startup launcher after activation: it may restore the earlier Compose configuration. Reapply the approved grading deployment script if the API alone must be started. If native Metal needs restarting, use the existing native-Qwen launcher from a normal macOS session, not a restricted agent shell.

To pause evaluation, create `STOP` in its private output directory; allow the current job to finish. Resume only by removing that marker and rerunning the identical approved command. Do not terminate Docker or delete volumes to stop a run. After 7 PM, stop only the newly launched connector process if external access is no longer needed; record its PID/log location during approved recovery. The old external-stop launcher targets the stale session and must not be assumed to manage the new connector. The temporary URL will change next time. Source and data do not require stopping the local services.

The private course repository is `https://github.com/qida866/GIIM-CS6120-Final`. Its previously published main is `7f81b327056d6b3f49051fd347063a0f4bd036da`. This update is prepared on `feature/cs6120-grading-final`, with no new push. The public `qida866/giim` and its main branch remain untouched. Private backups, raw reviewed pairs, credentials, model weights and runtime reports are outside the Git tree.
