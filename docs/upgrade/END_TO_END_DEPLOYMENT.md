# End-to-end local deployment

Run from the repository root. Existing GIIM and the Agent/MCP packages remain separate. Use project name `giim-event-lab` throughout so these commands cannot select existing application volumes. Never use `down -v` against valuable data.

Prerequisites: Docker Compose v2; sufficient free disk for BGE-M3 (~2.3 GB), Qwen3-4B (~2.5 GB), image layers and data; realistically at least 12–16 GB available host RAM for this stack. CPU inference is slow. The verification host has 48 GB but its Docker VM has only 7.75 GiB shared with other services. A 4 GiB Ollama cap can still be tight; watch memory and preserve failures. The CPU overlay disables the pinned llama-server's cross-request prompt cache (`LLAMA_ARG_CACHE_RAM=0`), whose default 8192 MiB allowance exceeded this container budget.

## First-time setup

```sh
mkdir -p .runs/event-lab .model_cache
python3 - <<'PY'
from pathlib import Path
import secrets, os
p = Path('.runs/event-lab/compose.env')
with p.open('x') as f:
    f.write('EVENT_LAB_DB_PASSWORD=' + secrets.token_hex(24) + '\n')
os.chmod(p, 0o600)
PY
# This function is used by all commands below.
lab() { docker compose -p giim-event-lab -f compose.event-lab.yml -f compose.event-lab.cpu.yml --env-file .runs/event-lab/compose.env "$@"; }
lab config --quiet
lab build api
lab up -d --wait postgres qdrant ollama
lab exec -T ollama ollama pull qwen3:4b
lab exec -T ollama ollama list
```

The environment file contains only a new lab database password; do not copy production credentials. Never change it after initializing Postgres without explicitly rotating the database role as well. `.runs`, `.model_cache` and model weights are excluded from Git. The CPU model volume persists across restarts. No API key is required. Model downloads and first BGE-M3 loading need network; optional `EVENT_LAB_MODEL_CACHE` may point to an existing compatible cache. The model snapshot is checked at runtime.

The API image runs UID 10001. On Linux, ensure its cache and output bind mounts are writable by that UID before initialization (adjust ownership of **only those new lab directories**, not the existing project data). On macOS Docker Desktop, host bind-mount ownership differs. If overriding the container user, set `TORCHINDUCTOR_CACHE_DIR=/tmp/giim-torch-cache` to avoid a missing passwd-entry error from PyTorch. The verification used an existing compatible dependency image and read-only cached weights; clean package installation was not retested from the network.

```sh
lab run --rm -T --no-deps api alembic upgrade head
lab run --rm -T --no-deps api python -m scripts.event_lab init
lab run --rm -T --no-deps api python -m scripts.event_lab fit --output /app/.runs/event-lab/baseline.json
lab up -d --no-deps --wait api
curl --fail http://127.0.0.1:18005/api/v1/ready
curl --fail http://127.0.0.1:18005/api/v1/event-lab/health
```

Open **http://127.0.0.1:18005/event-lab** and choose an authored example. API docs: `/docs`. Only API port 18005 is published, bound to loopback. Qdrant, Postgres and the CPU model are internal Docker services. There is no public deployment, authentication promise or production SLA.

Initialization refuses an existing collection and baseline fitting refuses an existing output. After successful first initialization, skip those steps on normal restart. Never delete production data to resolve this guard. A changed corpus/encoder produces a new collection name.

## Evaluation and operation

```sh
# Avoid holding a second BGE-M3 copy on small Docker VMs.
lab stop api
lab run --rm -T --no-deps api python -m scripts.event_lab evaluate \
  --model qwen3:4b --output /app/.runs/event-lab/evaluation-01
lab up -d --no-deps --wait api
# Resume only the same configuration and implementation:
# lab run --rm -T --no-deps api python -m scripts.event_lab evaluate \
#   --model qwen3:4b --output /app/.runs/event-lab/evaluation-01 --resume
lab logs --tail 50 api ollama
lab stop
# lab start  # restart existing services; no reinitialization
```

Do not run an evaluation and UI generation simultaneously. Request gates are per process, while Ollama serializes the service. Preserved raw predictions are append-only. A crashed evaluator may leave `.running`; investigate whether it is still active before manually removing that stale lock. Wrong hash/configuration on resume is a deliberate error. Use a new output directory after fixes.

Native GPU alternative: omit `compose.event-lab.cpu.yml`, run official native Ollama, pull the configured model and set `OLLAMA_BASE_URL` in the private Compose env file. The native path was **blocked on the verification host**; it is not the demonstrated deployment. Existing host port 11434 may be occupied: never replace unrelated services.

## Troubleshooting

- Catalog ready but generation fails: inspect local Ollama errors and memory; catalog health cannot detect a broken GPU runner.
- `model_missing_run_ollama_pull`: pull an allowed local model inside the selected runtime.
- HTTP 429: wait for the current request; do not create parallel retries.
- HTTP 503 / timeout: preserve the error; check service availability, memory and configured deadline. Never silently switch to a paid endpoint.
- EMPTY_CORPUS: initialize the correct corpus/encoder collection once.
- BUDGET_EXCEEDED: increase the configured evidence budget within limits or use shorter permitted excerpts; do not truncate away attribution.
- `unsupported_*citation`: generation was rejected. Do not disable validation.
- `baseline_encoder_or_split_mismatch`: refit training pairs into a new artifact for the current encoder/dataset.
- Docker memory pressure: stop only this lab's API during offline evaluation. Do not change unrelated containers or Docker memory settings automatically.

## Final memory observation

The saved 18-prediction evaluation completed with zero OOM counters, but a later audit after the successful browser run found one OOM-kill event. The daemon remained available and a short real generation recovered in 3.51 seconds. The exact cause is unresolved; shared Docker VM pressure is possible. Do not infer sustained stability from catalog health or the successful evaluation. Establish memory headroom and verify a sustained workload before unattended use. The recovery probe unloaded its model afterward. See [the final report](FINAL_IMPLEMENTATION_REPORT.md) for evidence and scope.
