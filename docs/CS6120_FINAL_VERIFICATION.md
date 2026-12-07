# Final verification record

> Historical December 5/6 record. For the deployed December 7 update, completed human review, fresh tests and partial formal study, use [the current delivery report](../FINAL_PROJECT_DELIVERY_REPORT.md). Earlier pending states below are preserved as history.

Date: December 5, 2026 local / December 6 UTC. Commands ran in the existing course worktree unless another directory is noted. No paid model call, cloud deployment, branch merge or remote push was performed.

## Final automated outcome

| Suite | Passed | Failed | Excluded |
|---|---:|---:|---:|
| Backend, including new course tests | 243 | 0 | 2 paid-provider tests |
| Agent/MCP, network disabled | 175 | 0 | 0 |
| Node frontend helpers | 4 | 0 | 0 |
| Total executed final tests | 422 | 0 | 2 |

Backend has one existing structlog warning; Agent/MCP has three SDK/websockets deprecation warnings. These are not failures. Intermediate runs found a mock missing the new runtime method, an overly broad split requirement on partial exports, and prompt assertions sensitive to line breaks. Fixes updated the mock contract, kept formal split gating at freeze time, and normalized whitespace in assertions without relaxing injection/citation expectations. Final tests passed after the fixes.

The tests use designated test PostgreSQL/Qdrant and isolated SQLite fixtures. Paid providers and large models are mocked there; separate real-service evidence establishes indexing, retrieval, generation, browser and network operation. No test writes human votes to the real 500-pair ledger.

## Commands actually executed

Backend, from sibling `work/mcp-validation` (its Compose mounts the course source):

```sh
docker compose -p giim-mcp-test -f compose.yml --env-file .env run --rm -T \
  -e GOOGLE_API_KEY= -e DEEPSEEK_API_KEY= -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
  api python -m pytest -q -p no:cacheprovider \
  -k 'not test_chat_basic and not test_chat_with_system_message'
```

Agent/MCP from the course root:

```sh
docker run --rm --network none -v "$PWD:/workspace" -w /workspace \
  -e PYTHONPATH=/workspace/apps/agent/src:/workspace/apps/mcp_server/src \
  --entrypoint sh giim-agent-task2-ab-ready:local \
  -c 'python -m pytest -q -p no:cacheprovider -c apps/agent/pyproject.toml apps/agent/tests apps/mcp_server/tests'
node --test tests/cs6120_frontend.test.cjs
node --check frontend/cs6120-team.js
node --check frontend/cs6120.js
git diff --check
```

Ruff check/format-check through the existing image:

```sh
docker run --rm -v "$PWD:/app" -w /app --entrypoint ruff giim-event-lab:local \
  check apps/api/src/cs6120 apps/api/src/event_lab apps/api/src/llm/ollama.py \
  scripts/cs6120_*.py scripts/event_lab*.py tests/test_cs6120*.py tests/test_event_lab*.py
docker run --rm -v "$PWD:/app" -w /app --entrypoint ruff giim-event-lab:local \
  format --check apps/api/src/cs6120 apps/api/src/event_lab scripts/cs6120_*.py \
  scripts/event_lab*.py tests/test_cs6120*.py tests/test_event_lab*.py
zsh -n scripts/cs6120_start.command scripts/cs6120_external.command scripts/cs6120_stop_external.command
```

Incremental indexing and full scan, using the existing private Compose overlay:

```sh
lab=(docker compose -p giim-event-lab -f compose.event-lab.yml -f compose.event-lab.cpu.yml \
  -f .runs/cs6120/override.json --env-file .runs/event-lab-upgrade/compose.env)
# Only course API was stopped while another encoder loaded.
"${lab[@]}" run --rm -T --no-deps -e OMP_NUM_THREADS=8 -e MKL_NUM_THREADS=8 \
  api python -m scripts.cs6120_index --batch-size 8
"${lab[@]}" run --rm -T --no-deps api python -m scripts.cs6120_verify \
  --collection event_lab_92a1f961f42d5550_b3de6a20125781ea \
  --output /app/.runs/event-lab/cs6120/reports-final-indexed
"${lab[@]}" up -d --no-deps --no-build --pull never --wait --wait-timeout 120 api
docker exec giim-event-lab-api-1 python -m scripts.cs6120_acceptance check \
  --database /app/.runs/event-lab/cs6120/review-v2.sqlite3
```

The readiness command returns **75/BLOCKED** intentionally because no human approvals exist. Do not change that to success.

Actual Desktop launchers were run with `--no-browser --non-interactive` for local startup, then external start and safe stop. Native Qwen generated a bounded warm-up response and `/api/ps` confirmed GPU residency. Real comparisons used `/api/v1/cs6120/analyses` with polling, followed by external browser interaction. Secure verification scripts read credentials privately, never printed them, used HTTPS certificate verification with the macOS CA bundle, and saved sanitized results. An initial host-Python CA-store failure was resolved by selecting the trusted OS bundle, not disabling TLS verification.

## Security and source scope

Before edits, source, PostgreSQL, Qdrant and review/auth configuration backups were made privately. No destructive migration was used. A scoped scan examined known active private credentials and high-confidence key signatures in candidate source plus 754 historical blobs. No exact active credential matched. Signature hits were historical placeholders and Markdown task-name anchors; values were not printed. Private environments, databases, model weights and credential files remain ignored. This is not a general proof of no possible secret.

The historical public remote is unchanged. No public publication or history rewrite was performed. The owner will provide a private destination. Preserve the working branch and use a normal push only after that destination is confirmed.

Final review hardening added two tests: submitted independent votes cannot be edited after disclosure during adjudication, and pairwise kappa uses independently observed marginals. The final rerun passed **243 backend tests**, for **422 total** with the unchanged 175 Agent/MCP and 4 frontend tests. Dependency validation found no broken requirements; 249 Python files parsed successfully. No new package was installed.
