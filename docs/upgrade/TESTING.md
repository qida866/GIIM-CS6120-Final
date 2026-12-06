# Verification commands and evidence boundaries

Run from the repository root unless stated otherwise. New tests use existing dependencies. No tests were deleted, xfail markers removed, or timeouts relaxed.

## Backend and lab regression

The actual validation reused the pre-existing `../mcp-validation/compose.yml` isolated test stack. Its bind mounts point to this worktree, with a dedicated test database and existing cached embedding weights. This is separate from original application data.

```sh
cd ../mcp-validation
docker compose -p giim-mcp-test -f compose.yml --env-file .env run --rm -T \
  -e GOOGLE_API_KEY= -e DEEPSEEK_API_KEY= \
  -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
  api python -m pytest -q -p no:cacheprovider \
  -k 'not test_chat_basic and not test_chat_with_system_message'
```

The two deselected existing tests call a paid provider. They cannot be executed within the $0 authorization. Other backend integration tests use real isolated Postgres/Qdrant where their fixtures require them; model fault tests use HTTPX MockTransport. The backend fixture safety checks must continue requiring a test database. Do not run this suite against original production data.

New modules cover strict input/schema bounds, multilingual normalization, actual windowing logic, invalid dimensions/NaN/zero vectors, cosine, caching, ranking/filter construction/deduplication, bounded context, missing vector service, exact citation validation, no-context generation constraints, invalid provider output, bounded retry/recovery/exhaustion, private error sanitization, typed API routes and 429, dataset leakage, training-only fitting, failure-inclusive metrics, append-only resume and configuration drift.

## Agent/MCP preserved suite

```sh
cd ../mcp-agent
docker run --rm --network none -v "$PWD:/workspace" -w /workspace \
  -e PYTHONPATH=/workspace/apps/agent/src:/workspace/apps/mcp_server/src \
  --entrypoint sh giim-agent-task2-ab-ready:local \
  -c 'python -m pytest -q -p no:cacheprovider -c apps/agent/pyproject.toml apps/agent/tests apps/mcp_server/tests'
```

The pre-existing prepared image provides pinned ADK/MCP dependencies. For a fresh environment follow `docs/mcp-agent.md`. This run makes no live Gemini call. One contended run had two subprocess timeouts; rerunning without simultaneous inference passed all 175. That is an observed resource sensitivity, not a reason to weaken tests.

## Formatting, syntax and dependencies

```sh
ruff check apps/api/src/event_lab apps/api/src/llm/ollama.py \
  tests/test_event_lab*.py tests/test_ollama_provider.py scripts/event_lab*.py
ruff format --check apps/api/src/event_lab apps/api/src/llm/ollama.py \
  tests/test_event_lab*.py tests/test_ollama_provider.py scripts/event_lab*.py
node --check frontend/event-lab.js
git diff --check
docker run --rm --network none --entrypoint python giim-event-lab:local -m pip check
```

Ruff was executed in the prepared agent image; syntax AST checks also ran for new Python modules. Existing touched backend files passed Ruff check without broad reformatting. The lab image was rebuilt from the previously available API dependency image with current application sources. No new Python package dependency was required. A cold `pip install` on a clean machine remains unverified.

## Real service and browser checks

Real lab stack: dedicated Postgres/Qdrant volumes, six actual BGE-M3-indexed authored reports, native structured Qwen3-4B CPU inference, current API and vanilla UI. Browser automation selected the bilingual example and clicked Analyze; both modes returned visible predictions, explanations, actual timings and evidence/citation flags. JSON export activation was attempted but browser download completion was not observed. Evaluation CLI exports are independently tested.

The three-mode evaluation uses six held-out authored pairs and nine training pairs for scalar thresholds. It invokes actual local generation, not MockTransport. Failure paths such as invented source IDs and transient 503 use deterministic mocked regressions; do not relabel those as real-model fault-recovery demonstrations. Native 8B Metal failure and CPU OOM are actual observed failures. Strict semantic prompt-injection resistance across arbitrary text and independent citation entailment are not established.

See FINAL_IMPLEMENTATION_REPORT.md for final counts, artifacts and limitations. Historical Gemini traces and publisher diagnostic results were not rerun or replaced.
