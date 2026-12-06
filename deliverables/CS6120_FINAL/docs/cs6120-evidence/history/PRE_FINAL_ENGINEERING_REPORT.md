# CS6120 completion and acceptance report

Current status: see the **December 5 professor acceptance preparation** update at the end and [current checklist](CS6120_ACCEPTANCE_CHECKLIST.md). Earlier sections retain historical measurements and limitations.
Verified locally on December 5, 2026. Working branch: `feature/event-intelligence-lab`; base commit `35a553d877b6891bf28e66ae6942f598165d1ee4`. This report describes uncommitted additive work, including the previously developed Event Lab baseline. No branch merge, GitHub push, GCP deployment or paid model API call was performed.

**The project is not yet ready for full professor acceptance.** The corpus threshold and local application mechanisms are implemented. Human annotation/full research evaluation and authenticated external-laptop access remain blocked on manual work. Local model results, including failures, are reported below without treating automatic label suggestions as ground truth.

## A. Existing features preserved

Before this course-completion task, GIIM already provided ingestion/deduplication, PostgreSQL, BGE-M3 embeddings, Qdrant retrieval, time-window clustering, event continuity, cross-lingual matching/verification, and the Agent/MCP system. The working tree also already contained an additive Event Lab: local Ollama/Qwen, pair classification, RAG/non-RAG comparison, synthetic fixtures, evaluation CLI and an isolated Compose stack. The initial [gap analysis](CS6120_GAP_ANALYSIS.md) records that baseline rather than retroactively claiming it as new work.

Original GIIM stores and containers were preserved. The initial original database audit found 3,994 stored article URLs, 3,989 unique content hashes and 3,983 indexed IDs/vectors. Publisher data was not copied into the shareable course lab. Regression coverage is evidence of compatibility, not certification of every production operation.

## B. Implemented or repaired in this task

- Licensed Wikinews import through existing ingestion deduplication; deterministic, resumable BGE-M3 indexing; full database/Qdrant verification separating articles from chunks.
- Real metadata, attribution, nullable dates, explicit undated-evidence policy and timestamped corpus reports. No translated publication dates were invented.
- Five hundred multilingual review candidates, with strictly provisional labels; improved follow-up sampling after inspecting a weak number-word match. Original candidate set and its ledger remain preserved.
- Protected annotation UI with corrections, review/reject/approve states, persistent progress, optimistic concurrency, revision history, and approved-only CSV/JSON/JSONL exports. Formula-safe CSV and reviewed-dataset validation are tested.
- Course overview, corpus, evaluation and system-status pages; actual historical metrics/configuration/error examples and downloadable measured results; real bilingual presets explicitly labeled unreviewed.
- Safe original links, input timestamp preservation, missing/unsafe/unverified-accessibility states, responsive tables, same-origin API requests and bounded background analysis polling.
- Per-user hashed credentials, role checks, expiring HttpOnly sessions, CSRF/origin checks, bounded inference/concurrency, maintenance mode and restricted demo routes. Fixed-prompt protected model verification exposes actual response/usage/timing, never raw Ollama administration.
- Cloudflare Tunnel + Access configuration and validated ingress syntax; no account/DNS/public exposure changes.
- CPU memory protection: opt-in dedicated lab BGE wrapper releases weights before Qwen generation, preserves prepared vectors and revalidates model identity on reload. Original GIIM's embedding client is untouched. Qwen unloads after generation.
- Lean model context preserves excerpts/attribution while retaining URLs/license/ranking in the evidence ledger/UI. Concise response instructions preserve uncertainty and strict quote/ID checks.

Core additions are in `apps/api/src/cs6120/`, `scripts/cs6120_*.py`, `frontend/cs6120*`, `compose.cs6120.yml`, `deploy/cs6120/` and corresponding tests. Existing Event Lab integration changed in `apps/api/src/event_lab/`, `frontend/event-lab*`, `article-input.js`, `citations.js`, `scripts/event_lab.py`, `compose.event-lab.cpu.yml`, lifecycle/routes, README and environment/ignore examples. See [architecture](CS6120_ARCHITECTURE.md) and [requirement-to-file traceability](CS6120_REQUIREMENTS_TRACEABILITY.md).

## C. Professor requirements

| Requirement | Status | Evidence / remaining work |
|---|---|---|
| At least 10,000 actual unique indexed articles | PASS | Full scan: 10,725 articles, 11,016 valid vectors, no invalid vectors |
| Real BGE-M3 and semantic Qdrant retrieval | PASS | Actual 1024D normalized encoding, cosine collection and bilingual query execution |
| Separate corpus and evaluation purpose; no fabricated labels | PASS for mechanisms | 500 automatic candidates; input/near-duplicate exclusions; split/annotation validation. Broader event-chain overlap still requires review |
| 300–500 human-reviewed pairs and meaningful paired study | BLOCKED | User confirmed no existing human labels; 0 approved candidates; review/adjudication then frozen run required |
| Real self-hosted Qwen and protected test endpoint | PASS locally | Qwen3-4B actual probe: 48 tokens, 8.47 s; no commercial fallback |
| Both RAG/non-RAG classification | PASS for one actual bilingual browser smoke | Both modes completed; strict citation checks passed; general reliability/accuracy not established |
| Three relationship labels and reproducible metrics | PASS for implementation | Schema, evaluator and regression suite; no assertion of all-class real-news accuracy |
| Clickable original evidence URLs | PASS locally | Actual retrieved Chinese Wikinews source opened in a new tab; individual link checks do not prove all sources reachable |
| Course pages and review workflow | PASS locally | Actual browser pages/screenshots; save/reload tested on v1 without approving labels |
| External HTTPS and professor backend verification | BLOCKED | Cloudflare account, hostname, Access identity/audience and separate-laptop test absent |
| Preserve existing GIIM | PASS for executed regressions | Original stores retained; backend and Agent/MCP tests passed |

## D. Corpus and candidate statistics

[Exact scan](cs6120-evidence/corpus-verification.json), timestamp `2026-12-05T07:54:57.638653+00:00`:

| Quantity | Verified value |
|---|---:|
| Unique stored articles / URLs / content hashes | 14,887 each |
| Unique real indexed articles | 10,725 |
| Total / valid dense vectors | 11,016 / 11,016 |
| Invalid vectors / duplicate indexed leads / missing or unsafe indexed URLs | 0 / 0 / 0 |
| Indexed languages | 33 |
| Manifest indexing coverage | 72.04% |
| Imported articles not yet indexed | 4,162 |
| Indexed articles with unknown/unparsed publication date | 6,968 |
| Real candidate pairs / cross-lingual pairs | 500 / 484 |
| Human-approved pairs | 0 |

Indexing stopped deliberately after the mandatory threshold to reserve shared Docker memory for live testing. It can resume without deleting data. Counts are unique articles, not chunk counts. Unknown ingestion/embedding job-failure totals are not reported as zero; preserved logs contain interrupted workers and repaired verification attempts.

Indexed language counts (source is the corresponding `Wikinews <language>` edition): en 3,766; es 1,010; fr 868; de 761; pt 720; pl 509; it 434; zh 316; ru 285; nl 220; ja 217; ta 175; sr 166; cs 162; sv 158; ca 109; he 95; fi 82; tr 81; el 75; eo 75; hu 69; uk 57; ar 56; fa 54; no 54; ko 37; bs 34; ro 28; bg 23; li 21; sq 7; th 1. Full database/source/month distributions are in the scan.

The historical source snapshot has parsed dates from 2004-12-04 to 2022-09-27; it is neither current-news coverage nor a balanced global sample. Available text is licensed/attributed; indexing uses shortened leads. Raw corpus, databases, credentials and weights stay private/ignored. See [dataset provenance and limitations](CS6120_DATASET.md).

Candidates suggest 167 SAME_EVENT, 167 FOLLOW_UP_EVENT and 166 UNRELATED_EVENT; 377 test and 123 validation. These are not final reviewed class counts. Reserved linked-page groups prevent known group reuse across splits, but do not establish independent broader event chains. No accuracy against suggestions is claimed.

## E. Actual model verification and local failures

Model: `qwen3:4b`, digest `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`, local Ollama CPU. BGE-M3 fingerprint `92a1f961f42d55504ff3efc81b208a4f9541ab53d5777c2a276285a257a685e1`. Fixed settings: temperature 0, seed 42, context 8,192, maximum output 1,024, Top-K 3, retrieval context bound 2,048 for the fresh comparison. CPU overlay timeout is 150 seconds per generation; overall analysis limit is 300 seconds. No external paid-provider keys/fallback were used.

The protected browser model probe returned `{"status":"ready","greeting":"Hello / 你好"}` in 8,469 ms (27 input + 21 output = 48 tokens). [Recorded probe](cs6120-evidence/model-probe.json). This status is process-local and resets when the API restarts.

Preserved failed attempts on the real English/Chinese 2008 Taipei Game Show voting candidate:

1. Initial browser Compare Both: Ollama HTTP 500 and browser timeout under shared memory pressure. API responsiveness degraded. Stopping only the lab API recovered the stack. An Ollama OOM flag existed but is not by itself proof of the timing of a new OOM. Fixed concurrent weight residency with opt-in release/unload behavior; tests verify original embedding client isolation.
2. `real-comparison-02`: non-RAG SUCCESS (1,204 tokens; 100.39 s inference); retrieval succeeded, but conservative request budget 8,244 exceeded 8,192. RAG correctly refused generation. Removed redundant URL/license/ranking fields from the *model prompt only*; full evidence ledger retained.
3. `real-comparison-03`: non-RAG SUCCESS (1,204 tokens; 87.58 s inference); RAG retrieval succeeded (4.14 s), but generation exceeded 150 seconds. Token usage for the failed generation is unknown, not zero. Added concise explanation/uncertainty/quote instructions without relaxing parsing or citation validation.

Private evidence is under `.runs/cs6120/`; original results are never overwritten. Final browser verification is recorded in the following evidence supplement after completion.

## F. Experimental results and limitations

The historical executed experiment has **six authored fictional test pairs**, not 500 reviewed real-news pairs. Its saved files and dashboard remain explicitly historical:

| Metric | Non-RAG | Semantic RAG |
|---|---:|---:|
| Accuracy | 5/6 = 0.8333 | 4/6 = 0.6667 |
| Macro-F1 | 0.8222 | 0.5556 |
| Macro-precision | 0.8889 | 0.5000 |
| Macro-recall | 0.8333 | 0.6667 |
| Mean inference latency | 23.99 s | 70.11 s |
| Median inference latency | 22.28 s | 74.06 s |

RAG introduced one regression, corrected none, and both modes confused a satellite launch with its later transmission milestone. It did not outperform non-RAG in this small smoke test. The 18 total historical predictions include six embedding-baseline predictions; they are not 18 independent test pairs. Full class scores/confusion matrices, failure counts and configuration are available on `/evaluation` and in `docs/upgrade/evidence`.

The fresh real-news comparison is functional evidence only. Its candidate label is not human ground truth. No real-news accuracy/F1, retrieval relevance score or causal RAG improvement can be claimed. Full study is blocked until review/adjudication and a frozen paired run. Do not tune on the final test set. Random-context and Top-K 10 are optional/unimplemented; Top-K 1/3/5 are available. Exact protocol and resumable commands: [evaluation](CS6120_EVALUATION.md).

## G. Deployment and verified local entry points

- [Project overview](http://127.0.0.1:18005/cs6120)
- [Event Intelligence Lab](http://127.0.0.1:18005/event-lab)
- [Corpus statistics](http://127.0.0.1:18005/corpus)
- [Historical evaluation](http://127.0.0.1:18005/evaluation)
- [System status / protected model verification](http://127.0.0.1:18005/system-status)
- [Protected annotation workspace](http://127.0.0.1:18005/annotation)

These localhost URLs work only on the hosting Mac. There is no verified external URL. The downloaded official `cloudflared 2026.12.0` accepted `deploy/cs6120/cloudflared.example.yml` with `ingress validate`; this proves syntax only. No login, tunnel creation, DNS change or connector service activation occurred. Only lab API localhost:18005 is exposed; database/vector/Ollama management ports are not publicly published by this stack.

## H. Tests and verification scope

Final command outputs and counts are recorded in the verification supplement. The backend suite uses designated test PostgreSQL/Qdrant services, while providers/encoders are mocked where appropriate. Agent/MCP tests use the real SDK contracts with mocked providers and no network. Node tests verify actual citation rendering helpers and date behavior. Real BGE indexing, Qdrant scans/retrieval, Qwen inference and browser checks are separate evidence; unit tests do not substitute for them.

Two existing paid-provider tests (`test_chat_basic`, `test_chat_with_system_message`) are deliberately deselected to avoid unauthorized paid calls; they were not removed or weakened. Warnings include existing structlog/SDK deprecations. Configuration, dependency, syntax, whitespace, URL and credential-exclusion checks are recorded separately. No full Git-history security audit or production load certification is claimed by this task.

## I. Remaining manual actions

1. Create actual reviewer/viewer accounts using interactive password entry from this checkout:

   ```sh
   python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user teammate1 --role reviewer
   python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user professor --role viewer
   ```

   Keep passwords private; do not paste them into chat. Temporary automated-verification credentials are revoked after checks. Reviewers use `/annotation`; [annotation guide](CS6120_ANNOTATION_GUIDE.md) explains labels, ambiguous cases, resuming and export. Approve/adjudicate 300–500 usable pairs, preserve immutable exports, and inspect broader event-chain leakage before freezing splits.
2. Convert approved JSON to evaluator JSONL and run a small reviewed validation experiment before the full test run. Use the exact paired command and `--resume` procedure in [evaluation](CS6120_EVALUATION.md). Keep CPU inference/indexing/full tests sequential. Export real metrics and update the dashboard's selected report; retain historical evidence.
3. Choose an owned hostname and configure Cloudflare Access for the intended identities. Then follow the account-changing commands in [deployment](CS6120_DEPLOYMENT.md): `cloudflared tunnel login`, `cloudflared tunnel create giim-cs6120`, `cloudflared tunnel route dns giim-cs6120 YOUR_ACTUAL_HOSTNAME`. Replace placeholders only after reviewing account settings; these commands were not executed here.
4. Fill the private tunnel config with the real UUID, credential path, hostname, team and audience. Set application `CS6120_PUBLIC_DEMO=1` and the exact HTTPS `CS6120_PUBLIC_ORIGIN`; recreate only lab API. Validate/run the connector, verify unauthorized access is denied and test from another laptop/network. Do not expose raw service management endpoints.
5. Keep the Mac awake and Docker/services running during the professor's access window. Follow the [demo guide](CS6120_DEMO_GUIDE.md). Record actual external success/failure without tokens before marking deployment PASS.

## J. Readiness assessment

The system has substantial verified local infrastructure and the mandatory corpus scale. Human annotation and the main academic comparison remain unfinished; authenticated external access has not been activated or tested. A functional single-pair success cannot establish reliability or research accuracy. Preserve failed runs and hardware limits in any presentation. Completion requires the manual steps above and their actual acceptance evidence.

## Final verification supplement

### Real bilingual browser comparison: PASS for execution

At approximately **08:16:35 UTC on December 5**, the actual Event Lab Compare Both run completed on the real English/Chinese Taipei Game Show candidate. Both modes returned SAME_EVENT, with unchanged strict structured-output and exact citation ID/quote validation. Actual displayed measurements:

| Mode | Inference | Retrieval | Prompt / generated tokens from Ollama trace |
|---|---:|---:|---:|
| Non-RAG | 82.468 s | Not requested | 977 / 215 |
| RAG | 129.695 s | 4.192 s | 1,497 / 271 |

BGE encoding: 2.396 s, input token counts 159/401, 1/2 chunks, 1,024 dimensions and displayed cosine similarity 0.7228. RAG retained one item within a 1,987-token conservative context bound; other Top-K candidates were omitted for budget. The two modes used the same Qwen digest/settings. Timings above are rounded UI values; provider token counts come from preserved actual Ollama traces. [Machine-readable functional summary](cs6120-evidence/real-comparison-summary.json) records these sources and their SHA-256 digests.

The retained Chinese report concerns Taiwan product awards, a different event. The model explicitly noted this mismatch in its uncertainty. The output also used an unverified English rendering “Joon Enterprise” for 鈊象電子 and conjectured date alignment despite a missing Chinese publication date. These are quality limitations, not facts endorsed by the application. Concise word-count instructions were advisory and not strictly followed. Quote/ID validation proves a quote came from supplied evidence, not semantic correctness. This single success establishes the end-to-end execution path; it does not erase earlier failures or establish research accuracy/reliability.

The retrieved **original article** link opened a new browser tab at the specific Chinese Wikinews article, whose title and May 22, 2008 date were visible. [Navigation evidence](cs6120-evidence/retrieved-source-navigation.json); [actual retrieved-evidence screenshot](cs6120-evidence/retrieved-evidence.png). An input English original had also been opened successfully. No generic homepage was substituted and no third-party page images were redistributed. The Chinese page currently links CC BY 4.0, whereas the imported historical dataset declares CC BY 2.5; the preserved snapshot attribution does not override current edition-specific terms.

### Final automated verification

**403 passed, 0 failed, 2 paid-provider tests deselected:**

- Backend: **224 passed**, 2 deselected, one existing structlog warning; 5.46 s. Includes actual designated test PostgreSQL/Qdrant integration plus mocked unit/provider cases.
- Agent/MCP: **175 passed**, three SDK deprecation warnings; 33.85 s, network disabled.
- Frontend helper tests: **4 passed**, zero failed; citation DOM/safe URL and date tests.
- Ruff: all checks passed, **49 files** format-clean. Python syntax: **134 files** compiled in memory. Five frontend JS syntax checks passed. Compose configuration, `pip check` and `git diff --check` passed.
- Working-tree bounded credential-pattern scan found no matches; raw data, review ledger and credential paths are ignored. This does not assert a new comprehensive history audit.

[Executed command record](cs6120-evidence/VERIFICATION_COMMANDS.md). Private raw outputs: `.runs/cs6120/backend-regression-final.txt`, `agent-regression-final.txt`, `frontend-tests-final.txt`, `lint-verification-final.txt`. Repeated test runs are not double-counted. The failed model attempts above are separate from automated test failures.

The in-app browser did not produce a download from the old Blob export. The repaired export uses a same-origin server attachment (authenticated in public-demo mode), preserves job ownership/expiry and refuses unfinished/failed jobs. The actual browser downloaded `giim-event-lab-analysis.json`; its real encoding result was parsed and verified as BGE-M3/1,024D. See `cs6120-evidence/browser-export-encoding.json`. Backend regression tests cover these boundaries. Browser/HTTP export verification and temporary credential revocation are recorded in the final closeout evidence.


### Closeout

The final protected Qwen probe passed at `2026-12-05T08:27:01.579035+00:00`: **6.044 seconds**, 27 prompt + 21 generated tokens, actual bilingual ready response. [Final probe](cs6120-evidence/model-probe-final.json). The earlier 8.47-second probe remains preserved separately.

The temporary `local-verification` account was revoked, with no other accounts altered. Its existing browser session was rejected and `/annotation` redirected to sign-in. An unauthenticated model-test request received HTTP 401 without inference. There are currently no configured course reviewer/viewer accounts: create them privately using the commands in section I. The real downloaded encoding JSON and [closeout evidence](cs6120-evidence/closeout.json) confirm the server export repair. Original and lab API/PostgreSQL containers remained healthy; Qdrant containers remained running.

All eight requested CS6120 reports are present, plus the annotation guide and sanitized verification evidence. Raw data, ledger/history, model traces and credentials remain private. Work is left uncommitted on the existing feature branch; no remote changes were made. The verified local demonstration is available, but full professor acceptance remains **BLOCKED** on human review/full evaluation and external authenticated access verification.

## December 5 professor acceptance preparation — current state

This update supersedes the earlier current-state statements about CPU-only operation, no configured accounts and a required purchased domain. Historical outcomes above remain preserved.

- **Native GPU is working:** the user launched the official native Ollama runtime from the normal macOS session. The course API now uses the same qwen3:4b Q4 weights with Metal; original GIIM services/data and the CPU fallback remain intact. A real authenticated bilingual probe completed in 1.35 s. See [benchmark methodology, configurations and results](CS6120_LATENCY_BENCHMARK.md).
- **Real UI comparison completed:** three real multilingual pairs × two modes, actual BGE/Qdrant/Qwen, strict quote/ID checks, downloaded JSON evidence and sampled original publisher links. Inference was 1.83–4.81 s, full per-mode time 2.27–14.17 s. These are usability observations, not research accuracy estimates.
- **Semantic acceptance is not complete:** Discovery launch/landing was labeled SAME by both modes with incorrect milestone reasoning. The unrelated RAG answer also infers an unsupported date. Retrieved context can be irrelevant. No labels or validators were changed to manufacture success.
- **Review preparation:** one requested reviewer account exists; credentials were delivered privately in a local file. All 500 real candidates remain pending; approved exports are correctly empty. Teammate usernames and professor viewer credentials still require setup.
- **Evaluation automation:** a review gate, consistent backup, immutable dataset/corpus fingerprints and resumable two-mode watcher are implemented/tested. The full evaluation has not run because human-reviewed data is not available.
- **Temporary access:** current official Cloudflare supports an email-PIN-protected Quick Tunnel without an owned domain; GIIM also requires its existing application login. The helper checks port bindings and anonymous-denial behavior before exposure, and closes the connector before restoring local mode. Local protection verification passed. No external tunnel, purchase, account enrollment, DNS change or deployment was performed.
- **Regression verification:** 231 backend, 175 Agent/MCP and four frontend tests passed (410 total); the same two paid-provider tests were excluded. Formatting/syntax/configuration checks and Desktop launcher verification supplement these tests. Test outputs remain private under `.runs/cs6120/acceptance/`.

Use the [complete website walkthrough and requirement checklist](CS6120_ACCEPTANCE_CHECKLIST.md), [demo guide with actual failure disclosure](CS6120_DEMO_GUIDE.md), [evaluation procedure](CS6120_EVALUATION.md), and [temporary HTTPS activation/recovery guide](CS6120_TEMPORARY_HTTPS.md). Public sanitized evidence preserves measured outputs and errors without credentials or the private corpus/review ledger. External activation remains subject to owner approval and real browser/email-PIN/separate-device verification. Full professor acceptance is **not yet achieved**.

### Files added or updated for this preparation

Runtime/verification additions: `compose.cs6120.metal.yml`; `scripts/cs6120_native.sh`, `cs6120_benchmark.py`, `cs6120_benchmark_fixture.py`, `cs6120_acceptance.py`, `cs6120_evaluate_when_ready.sh`, `cs6120_quick_tunnel.py`, `cs6120_tunnel_checks.py`; `tests/test_cs6120_acceptance.py` and `tests/test_cs6120_tunnel.py`.

Documentation: README, current architecture/deployment/evaluation/annotation/demo/traceability/final reports, plus `CS6120_ACCEPTANCE_CHECKLIST.md`, `CS6120_LATENCY_BENCHMARK.md`, `CS6120_TEMPORARY_HTTPS.md` and sanitized benchmark/browser/preparation JSON in `docs/cs6120-evidence/`. [Final executed test/check summary](cs6120-evidence/professor-preparation.json) contains commands, counts and private log hashes.

Private local changes include the native runtime/model cache, account/password delivery file, API overlay with rollback copy, updated Desktop launcher, v3 demo examples and preserved benchmark/browser logs. These stay ignored and must not be included in a public commit. Existing classifier, citation validator, original ingestion/event pipeline and annotations were not changed to obtain these results.
