# Reproducing the public CS6120 anonymous demo

Repository: https://github.com/qida866/GIIM-CS6120-Final (public). Source baseline: `cc08cc4447e88f5636f78289237a2eefb52c0c63`; this is the initial packaging baseline; the current grading feature adds anonymous access and frozen paired evaluation. The existing public `qida866/giim` repository is a separate project destination and is not modified by this delivery.

## What is included and excluded

Included: `apps/api`, `apps/agent`, `apps/mcp_server`, `frontend`, `scripts`, `alembic`, Docker/Compose configuration, dependency locks, tests, authored smoke fixtures, aggregate results, attributed development examples, screenshots and course reports. No implementation requires copying a developer's credentials.

Excluded: private `.env` files, account/password files, session state, SQLite/PostgreSQL/vector databases and dumps, raw corpus downloads, annotation ledgers, local predictions and model weights. These are generated locally. Public GitHub visibility does not authorize redistribution of publisher material. Follow [dataset provenance](CS6120_DATASET.md) and [licensing](licensing.md); no new source-code license is granted by this publication.

## Fresh-machine prerequisites

Use Docker Desktop/Engine with Compose v2, Python 3, Node.js (frontend tests), Git, and internet access for dependencies, the licensed corpus and model downloads. Allow at least 12–16 GB available host RAM and enough disk for image layers, BGE-M3, Qwen and databases. CPU inference is slow. The final demo used native Apple Metal, Qwen3-4B Q4, 16,384 context and temperature 0; the portable CPU configuration below is a fallback with context 8,192, unload-on-completion and embedding release. It is not the frozen formal model configuration or a reproduction of native GPU latency. The optional Metal overlay retains the recorded context 16,384 and keep-alive 300; neither configuration is changed by this anonymous-access update.

Clone this public repository without credentials. Never embed a token in its URL:

```sh
git clone https://github.com/qida866/GIIM-CS6120-Final.git
cd GIIM-CS6120-Final
mkdir -p .runs/event-lab .runs/cs6120 .model_cache
python3 - <<'PY'
from pathlib import Path
import os, secrets
p = Path('.runs/event-lab/compose.env')
fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as stream:
    stream.write('EVENT_LAB_DB_PASSWORD=' + secrets.token_hex(24) + '\n')
PY
lab() {
  docker compose -p giim-cs6120-final \
    -f compose.event-lab.yml -f compose.event-lab.cpu.yml -f compose.cs6120.yml \
    --env-file .runs/event-lab/compose.env "$@"
}
lab config --quiet
lab build api
lab up -d --wait postgres qdrant ollama
lab exec -T ollama ollama pull qwen3:4b
lab run --rm -T --no-deps api alembic upgrade head
```

These instructions target a **new isolated installation**. If port 18005 is already in use, choose a free `EVENT_LAB_PORT` in the private env file. Never stop the existing website or use `down -v` to free resources. Keep the generated database password unchanged after PostgreSQL initialization unless performing a coordinated credential rotation. On Linux, grant container UID 10001 write access only to the new bind-mount directories; see [deployment details](upgrade/END_TO_END_DEPLOYMENT.md).

## Reproduce the real news corpus

Download the reviewed Wikinews text snapshot locally. The importer rejects a different SHA-256 rather than silently accepting changed data. Required SHA-256: `b03da8d71ada96779e860e29a523a7e9f8bf5de3b595b45fd3c12d53b81958fa`.

```sh
curl --fail --location --retry 2 \
  'https://huggingface.co/datasets/Fumika/Wikinews-multilingual/resolve/main/en_and_linked_multilingual_wikinews-v1.jsonl' \
  -o .runs/cs6120/wikinews.jsonl
lab run --rm -T --no-deps api python -m scripts.cs6120_import \
  --source /app/.runs/event-lab/cs6120/wikinews.jsonl \
  --output /app/.runs/event-lab/cs6120/corpus.jsonl --import-database
lab run --rm -T --no-deps -e OMP_NUM_THREADS=8 -e MKL_NUM_THREADS=8 \
  api python -m scripts.cs6120_index --batch-size 8
```

Run indexing sequentially before starting the API; it can resume with matching corpus/encoder fingerprints. It reuses BGE-M3 and does not delete collections. If the upstream download changes, obtain the reviewed revision or review a new snapshot explicitly; do not disable the checksum guard. The recorded final corpus had 14,887 indexed articles, 15,317 vectors and 33 languages. Those are historical observed counts, not a substitute for validating your own import.

Copy the actual collection name printed by indexing, then scan into a new output directory (replace the placeholder below):

```sh
lab run --rm -T --no-deps api python -m scripts.cs6120_verify \
  --collection YOUR_COLLECTION_FROM_INDEXING \
  --output /app/.runs/event-lab/cs6120/reports
lab run --rm -T --no-deps api python -m scripts.cs6120_candidates \
  --corpus /app/.runs/event-lab/cs6120/corpus.jsonl \
  --output /app/.runs/event-lab/cs6120/candidates.jsonl \
  --review-db /app/.runs/event-lab/cs6120/review.sqlite3
```

The corpus retains original Wikinews URLs, curator/source provenance and license attribution. Missing dates remain unknown. Candidates are automatically suggested examples, **not human annotations**. The generator refuses to overwrite its output; preserve completed review data.

## Optional protected accounts and review assignments

Public viewing and bounded inference do not require an account. You can start the API with `lab up -d --no-deps --wait api` after indexing. Annotation and administration fail closed until accounts are configured. For review work, use the existing interactive hashing utility; enter new unique passwords privately. Do not reuse the hosting Mac's demonstration credentials. The example usernames below are newly created local identities:

```sh
python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user owner --role owner
python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user reviewer1 --role reviewer
python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user reviewer2 --role reviewer
python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user professor --role viewer
lab run --rm -T --no-deps api python - <<'PY'
from pathlib import Path
from src.cs6120.team_store import TeamStore
print(TeamStore(Path('/app/.runs/event-lab/cs6120/review.sqlite3')).assign(
    ['owner', 'reviewer1', 'reviewer2'], overlap=60))
PY
lab up -d --no-deps --wait api
```

Open http://localhost:18005/cs6120 and the connected `/event-lab`, `/corpus`, `/annotation`, `/evaluation`, `/system-status` pages. Overview, Event Lab, Corpus, Evaluation and System Status are anonymous by default; use `/cs6120/login` only for protected work. Secure cookies are retained, so use `localhost` locally or HTTPS externally. Annotation requires reviewer/owner permissions; the professor viewer cannot modify annotations. The 500-pair ledger and its assignments are local data. Follow [annotation guidelines](CS6120_ANNOTATION_GUIDE.md) and [team workflow](CS6120_TEAM_GUIDE.md). Existing assignments cannot be silently changed by rerunning setup.

For the recorded native Metal configuration, install/start native Ollama using [the native guide](CS6120_LATENCY_BENCHMARK.md) and `scripts/cs6120_native.sh`, then append `-f compose.cs6120.metal.yml` to the Compose helper. Keep raw Ollama on loopback. Do not assume GPU acceleration merely because its model catalog is reachable; use the bounded System Status model probe and inspect actual GPU residency.

## Evaluation and tests

Human review/adjudication must finish before a formal evaluation. On the hosting Mac it is complete; a fresh reproduction must obtain its own genuine reviews. The live grading run uses the non-disruptive HTTP evaluator in [the current protocol](CS6120_EVALUATION.md). The [evaluation protocol](CS6120_EVALUATION.md) explains approved-only export, development quarantine, immutable snapshots, matching RAG/non-RAG settings and resumable predictions. Never replace human labels with automatic suggestions. The existing automatic evaluation shell wrapper contains host-specific private configuration defaults; adapt them to the new checkout before using it. Offline evaluation can stop its own API and must be scheduled outside a live demo.

For backend tests on this new installation, create a **separate** test database once and migrate it using the private environment inside the container:

```sh
lab exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" giim_cs6120_test'
lab run --rm -T --no-deps api sh -c \
  'export DATABASE_URL="${DATABASE_URL%/*}/giim_cs6120_test"; alembic upgrade head'
lab run --rm -T --no-deps -e GOOGLE_API_KEY= -e DEEPSEEK_API_KEY= -e OPENAI_API_KEY= api sh -c \
  'export TEST_DATABASE_URL="${DATABASE_URL%/*}/giim_cs6120_test"; python -m pytest -q -p no:cacheprovider -k "not test_chat_basic and not test_chat_with_system_message"'
node --test tests/cs6120_frontend.test.cjs
```

Skip `createdb` if that dedicated test database already exists; do not drop it. Node.js is needed for frontend tests. Tests enforce a `_test` database suffix. Two paid-provider tests are excluded deliberately; do not run them without provider credentials and spending approval. Agent/MCP dependencies are separate: follow [Agent/MCP setup and tests](mcp-agent.md). Historical verified results are in [the final verification record](CS6120_FINAL_VERIFICATION.md); the private publication audit records fresh checks separately. A complete clean-machine image build, corpus download/index and GPU run were not repeated during publication, to avoid interrupting the live website.

## Restore private study artifacts without resetting data

A fresh clone does not contain the original review ledger, frozen labels or prediction records. The completed aggregate report is in `deliverables/CS6120_FINAL_SUBMISSION/`. Do not present new heuristic candidates as the original approvals or run the evaluator to manufacture the recorded results.

For an authorized backup restoration, use a **new isolated Compose project and empty destination directories**, never the currently running installation. Restore the private corpus and review ledger to the paths configured by `compose.cs6120.yml`; preserve account files separately. Restore `frozen-v3/` and `formal-evaluation/` under your private `.runs/cs6120/` directory, including `manifest.json`, `reviewed.jsonl`, `evaluation_config.json` and `predictions.jsonl`. Set these container paths in the private Compose env file:

```dotenv
CS6120_FROZEN_DATASET_DIR=/app/.runs/event-lab/cs6120/frozen-v3
CS6120_FORMAL_EVALUATION_DIR=/app/.runs/event-lab/cs6120/formal-evaluation
```

Verify backup checksums and ledger state before starting that new installation. Do not overwrite a nonempty destination. For PostgreSQL and Qdrant, follow [backup/restore operations](deployment.md), using only the new project's services/volumes; alternatively rebuild the vector index from the checksum-verified corpus using the importer/indexer above. Never attach the live Mac's volumes to a second writable instance. Model weights must be downloaded separately. The upstream corpus URL and model tags can change: the corpus checksum fails closed, and historical model/encoder fingerprints must match before claiming exact reproduction. CPU latency is not comparable to the recorded native Metal run.

## HTTPS and GitHub access

The repository does not deploy or restart the current website. For a new host, install the official `cloudflared` CLI and run `cloudflared tunnel --url http://localhost:18005` in a separate terminal. Set `CS6120_PUBLIC_ORIGIN` in the private Compose env file to the exact HTTPS origin it prints, then run `lab up -d --no-deps api` on that new installation. Keep both demo flags at their default `1`. Verify all five public pages and the protected annotation boundary before sharing. The older [application-protected temporary HTTPS guide](CS6120_TEMPORARY_HTTPS.md) describes the all-login option, not the default anonymous configuration. Do not expose raw Ollama, PostgreSQL or Qdrant. The existing one-click launchers are historical host-specific helpers and may load an older private override. Use the Compose recipe above on a new computer; do not copy those private overrides or run the launchers blindly. Temporary tunnel URLs can change.

To invite teammates or the professor, open this repository on GitHub → **Settings → Collaborators → Add people**, select each person's GitHub account, and send the invitation. Public read/clone access needs no invitation; invitations grant collaboration access. Website usernames/passwords are unrelated to GitHub accounts. No invitations are sent by the publication process.

For a private repository owned by a personal account, GitHub collaborator access includes **write access**, not a selectable read-only role. If the professor should only view the project, share the application viewer account/report or discuss an organization-based repository with read permissions before changing ownership. See [GitHub invitation instructions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository) and [personal repository permissions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository).
