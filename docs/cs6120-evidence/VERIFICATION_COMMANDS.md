# Executed verification commands

Run from the `work/mcp-agent` checkout unless stated otherwise. Private environment files contain credentials and are not included in this evidence directory. Commands below were executed locally; account-changing Cloudflare commands in the deployment guide were not executed.

## Backend regression (designated test services)

From sibling `work/mcp-validation`, whose Compose configuration mounts this checkout:

```sh
docker compose -p giim-mcp-test -f compose.yml --env-file .env run --rm -T \
  -e GOOGLE_API_KEY= -e DEEPSEEK_API_KEY= \
  -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
  api python -m pytest -q -p no:cacheprovider \
  -k 'not test_chat_basic and not test_chat_with_system_message'
```

## Agent/MCP regression, no network

```sh
docker run --rm --network none -v "$PWD:/workspace" -w /workspace \
  -e PYTHONPATH=/workspace/apps/agent/src:/workspace/apps/mcp_server/src \
  --entrypoint sh giim-agent-task2-ab-ready:local \
  -c 'python -m pytest -q -p no:cacheprovider -c apps/agent/pyproject.toml apps/agent/tests apps/mcp_server/tests'
```

## Frontend and configuration

```sh
node --test tests/cs6120_frontend.test.cjs
node --check frontend/cs6120.js
node --check frontend/cs6120-login.js
node --check frontend/event-lab.js
node --check frontend/citations.js
node --check frontend/article-input.js
git diff --check
docker compose -p giim-event-lab -f compose.event-lab.yml \
  -f compose.event-lab.cpu.yml -f compose.cs6120.yml \
  -f .runs/cs6120/override.json --env-file .runs/event-lab-upgrade/compose.env config --quiet
docker exec giim-event-lab-api-1 python -m pip check
.runs/cs6120/tools/cloudflared tunnel \
  --config deploy/cs6120/cloudflared.example.yml ingress validate
```

Python syntax was checked with `compile(path.read_bytes(), str(path), 'exec')` over `apps/api/src` and `scripts` (134 Python files), without writing bytecode into read-only source mounts. Ruff commands and final test counts are in the final report supplement. Working-tree private-key/Google-key/GitHub-token patterns were scanned without displaying values; no matches. Private corpus, ledger, local credentials and existing Gemini credential paths were confirmed ignored with `git check-ignore`. This limited check is not a comprehensive history audit.

## Real corpus / model checks

Actual indexing used:

```sh
docker compose -p giim-event-lab -f compose.event-lab.yml -f compose.event-lab.cpu.yml \
  -f .runs/cs6120/override.json --env-file .runs/event-lab-upgrade/compose.env \
  run --rm -T --no-deps -e OMP_NUM_THREADS=8 -e MKL_NUM_THREADS=8 \
  api python -m scripts.cs6120_index --batch-size 8
```

Indexing was interrupted safely after the threshold, then full `scripts.cs6120_verify` scanned the frozen collection. Exact data/model hashes and collection name are in `corpus-verification.json`. Source import/index logs remain private; no corpus dump is committed.

The real frontend checks used the browser at localhost:18005: course navigation, protected reviewer login, save-needs-review/reload, corpus/evaluation/status pages, protected model probe, preset bilingual comparison and original-link navigation. The first comparison failed; subsequent API retests and final browser outcome are preserved in the final report. These browser actions execute actual local services; they are separate from mocked tests. No paid model endpoint was invoked.
