# Upgrade progress

## November 30, 2026 — audit and baseline

- Clean baseline `35a553d`, new local branch `feature/event-intelligence-lab`.
- Hardware and existing components inspected. Audit and ordered implementation plan written before code edits.
- Backend baseline: 130 passed, 2 paid tests deselected. Agent baseline in progress.
- Native Ollama 0.40.19 official macOS runtime downloading into ignored `.runs/event-lab-upgrade`; no global installation or paid API call.
- Next: provider implementation and local runtime startup, encoding/retrieval and structured pair service.
- Research-quality three-way labeled dataset/human annotation is missing from the public baseline. Synthetic smoke evaluation will not be represented as research accuracy.

## December 1, 2026 UTC — implementation and real runtime checkpoint

- Existing baselines executed: 130 backend passed (two paid-provider tests deselected), 175 Agent/MCP passed. Initial new suite: 47 passed; final regression rerun pending.
- Implemented isolated Event Lab API/UI, real bge-m3 encoding/chunking, versioned Qdrant corpus, native Ollama structured generation, strict citation ID/quote validation, training-only scalar baseline and resumable evaluation.
- Six authored corpus documents indexed in a new collection; nine training pairs fitted without test-set tuning. Real bilingual cosine 0.771905; 1024 dimensions, actual tokenizer counts 16/20.
- Native Ollama 0.40.19 downloaded Qwen3-8B but generation failed HTTP 500 during Metal command-queue initialization. CPU option on native runtime also failed. These are preserved failures, not successful inference.
- Isolated official Docker Ollama CPU runtime with Qwen3-4B generated a real JSON readiness response in 6.38 seconds (18 prompt / 10 output tokens). Container bounded to 4 GiB and four CPUs; original application containers/data unchanged.
- Next: actual API comparisons/evaluation, additional failure-path tests, full regression, deployment documentation and UI verification. No paid model calls or push.

## December 1, 2026 UTC — runtime fixes and browser evidence

- Browser-driven EN/ZH comparison succeeded with real Qwen3-4B: SAME_EVENT in both modes; 33.27 s / 92.18 s inference; three real Qdrant excerpts, two validated citations. Screenshot saved, then visual review found inherited global search-form CSS breaking the lab form at narrow widths; scoped form override added, fresh visual verification pending.
- First CPU comparison rejected an invented no-context citation and saw a model HTTP 500. Added evidence-specific JSON schema (zero citation items without context, allowed-ID enum with context) while preserving post-generation checks.
- Longer first evaluation recorded cgroup OOM kill. Partial predictions/log retained under evaluation-01. Pinned llama-server prompt-cache default is 8192 MiB, above the 4 GiB container bound; CPU overlay now sets LLAMA_ARG_CACHE_RAM=0. Run evaluation-02 under the changed runtime; do not overwrite initial failure.
- Existing Agent/MCP full suite: resource-contended run had 173 pass / two subprocess timeouts; isolated rerun 175 passed, 3 existing warnings, 34.00 s. No agent implementation or timeout weakened.
- Backend full suite reached 187 passed, 2 paid tests deselected, 1 existing warning, 4.39 s. New evaluator regression caught a missing image-local Compose-file hashing dependency; removed that assumption, retained source/config hashes. Last targeted provider/service robustness checks: 22 passed.
- No remote paid calls, push or existing-data changes. Offline evaluation runs with only the new lab API stopped to avoid duplicate BGE-M3 memory.

- Final provider hardening: malformed non-object message now returns a safe local error; transport errors are sanitized; failed inference records actual elapsed time. 22 relevant provider/service tests passed after these changes.
- Runtime log confirms prompt cache disabled; new container cgroup counters initially show zero OOM events. Fresh full evaluation running separately from regression work.
- Credential-pattern candidate scan found two pre-existing documentation paths for review; no values printed. No new credentials or runtime data staged.

- Ruff check passes for all new modules plus touched backend files; 19 new/related Python files pass format check. New Python AST syntax and Node JavaScript syntax checks pass. Built current API image on cached dependency base; `pip check` reports no broken requirements.
- Candidate credential-pattern findings were confirmed to be existing Markdown anchor matches; no secret values printed. `.runs` remains ignored.
- Runtime evaluation-02 has passed multiple sequential requests with cache disabled and zero new cgroup OOM events so far. A genuine RAG follow-up misclassification is retained, not prompt-tuned away.

## Final checkpoint — December 1, 2026 UTC

- CORE REQUIREMENTS VERIFIED locally; final report and all requested academic/deployment documents completed.
- Final full backend suite: 190 passed / 2 paid tests deselected / 1 warning (23.86 s). Preserved Agent/MCP suite: 175 passed / 3 warnings (34.00 s isolated).
- Evaluation-02: 18/18 valid predictions; baseline 4/6, no-RAG 5/6, RAG 4/6 correct. One RAG regression, zero improvements. 9,436 actual runtime tokens; zero new OOM events. These are authored smoke fixtures, not research performance.
- Real resume preserves predictions byte-for-byte; published reviewed authored-only artifacts under docs/upgrade/evidence. Initial failures and partial evaluation-01 remain untouched.
- API restored from rebuilt image without code bind mounts. Final browser comparison passes (37.43 / 94.08 s inference); actual screenshot saved. Narrow 319 px and desktop 1280 px layout checks show no horizontal overflow. Viewport reset afterward.
- Native failed test server stopped; downloaded models preserved. CPU lab stack remains running on localhost18005. Original services/data unchanged.
- No commit, push, merge, paid model request or public deployment. Current classifier/evaluator SHA matches the saved evaluation configuration.
- Remaining: independent permitted annotations, real-news quality/entailment evaluation, native Metal repair, clean dependency installation, browser download completion. See FINAL_IMPLEMENTATION_REPORT.md for exact boundaries.

### Final audit addendum

- Completed the 63-file inventory; final Ruff/format, syntax, JSON, local-link and diff checks passed. Candidate credential-pattern scan found no matches in new/modified text files.
- Later cgroup check found one OOM kill after the saved zero-counter evaluation checkpoint. Daemon remained running; exact cause unresolved. Real structured recovery probe passed HTTP 200 in 3.51 s (19 prompt / 6 generated tokens), then unloaded the model. Preserved both observations; sustained shared-VM memory reliability remains an operational limitation. No implementation changes or unrelated service changes were made during this final audit.
