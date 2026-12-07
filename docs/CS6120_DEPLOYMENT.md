# CS6120 local deployment and protected professor access

Current status: the application-authenticated temporary HTTPS preview was verified during final delivery; a separate professor-device check remains pending. The earlier email-gated/domain preparation notes are historical. Use the [current reproduction guide](CS6120_REPRODUCING.md) for a clean checkout, [access sheet](CS6120_ACCESS_AND_HANDOFF.md) for the recorded preview, and the launcher’s current URL for an active session. A named Tunnel + Access deployment is an optional custom-domain alternative, not a completed deployment. No domain purchase is required for the temporary application-authenticated route.

The current Mac uses verified native Metal Qwen3-4B through the private API override; see [the measured configuration and rollback](CS6120_LATENCY_BENCHMARK.md). The CPU setup below is retained as a portable fallback and historical baseline, not the current latency configuration.

## Local prerequisite and data preparation

Work from the GIIM checkout with Docker Compose v2, the existing locked API dependencies and adequate Docker VM memory. This Mac has 48 GB host RAM but only approximately 7.75 GiB allocated to Docker, shared with existing services. Run indexing, full tests and generation sequentially. The CPU overlay caps Ollama at 4 GiB and disables its cross-request prompt cache. `OLLAMA_KEEP_ALIVE_SECONDS=0` unloads Qwen after each completed request. The CPU overlay also enables `EVENT_LAB_RELEASE_EMBEDDINGS=1`: the lab uses a dedicated instance of the existing BGE wrapper, releases its weights before generation, and revalidates its fingerprint when reloaded. Prepared vectors and evidence remain available; the original GIIM embedding client is untouched. Cold starts affect latency. Concurrent indexing/generation remains unsupported on this shared VM. Do not stop unrelated containers or increase global resource allocations without approval.

Follow [the existing isolated-stack instructions](upgrade/END_TO_END_DEPLOYMENT.md) for the private DB password, initial migration, model weights and BGE cache. No original GIIM volume is reused. Add `-f compose.cs6120.yml` to the Compose invocation. Example shell helper, after preparing the private env file:

```sh
lab() {
  docker compose -p giim-event-lab \
    -f compose.event-lab.yml -f compose.event-lab.cpu.yml -f compose.cs6120.yml \
    --env-file .runs/event-lab/compose.env "$@"
}
mkdir -p .runs/cs6120
curl --fail --location --retry 2 \
  'https://huggingface.co/datasets/Fumika/Wikinews-multilingual/resolve/main/en_and_linked_multilingual_wikinews-v1.jsonl' \
  -o .runs/cs6120/wikinews.jsonl
# The importer verifies the reviewed SHA-256 before accepting any row.
lab run --rm -T --no-deps api python -m scripts.cs6120_import \
  --source /app/.runs/event-lab/cs6120/wikinews.jsonl \
  --output /app/.runs/event-lab/cs6120/corpus.jsonl --import-database
lab stop api
lab run --rm -T --no-deps -e OMP_NUM_THREADS=8 -e MKL_NUM_THREADS=8 \
  api python -m scripts.cs6120_index --batch-size 8
```

The indexer resumes by deterministic IDs and matching corpus/encoder fingerprints. It never deletes/replaces a collection. Do not run two index workers simultaneously. Save stdout privately; an interrupted last batch can be repeated safely. Download size is approximately 45 MB. Raw text, weights, reviewer identities and credentials stay in ignored private directories.

Run exact verification using the collection printed by indexing:

```sh
lab run --rm -T --no-deps api python -m scripts.cs6120_verify \
  --collection event_lab_92a1f961f42d5550_b3de6a20125781ea \
  --output /app/.runs/event-lab/cs6120/reports
```

The output directory must be new to preserve evidence. For refresh, use `reports-YYYYMMDD-HHMMSS` and update `CS6120_REPORT_DIR` in your private override. Dashboard counts are explicitly timestamped snapshots; reloading the UI does not rescan the entire vector database.

Prepare candidates and reviewer credentials:

```sh
lab run --rm -T --no-deps api python -m scripts.cs6120_candidates \
  --corpus /app/.runs/event-lab/cs6120/corpus.jsonl \
  --output /app/.runs/event-lab/cs6120/candidates.jsonl \
  --review-db /app/.runs/event-lab/cs6120/review.sqlite3
python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user teammate1 --role reviewer
python3 -m scripts.cs6120_access --file .runs/cs6120/access.json --user professor --role viewer
lab up -d api
```

Passwords are entered interactively, hashed with PBKDF2 and not placed in shell history. Keep credentials and review backups private. Candidate generation refuses to overwrite its output; do not rerun it after review as a way to reset progress. Read-only viewers cannot access annotation/export endpoints. Do not treat the temporary automated-verification account as a professor account.

Configure `CS6120_EXAMPLES_PATH` to a licensed example JSON with `examples` entries containing `name`, `article_a`, `article_b`, `source_urls`, `as_of`, `include_undated` and honest `provenance`. Without it, the historical authored fixtures remain available and labeled fictional. Configure `CS6120_EVALUATION_DIR` to a completed evaluator output directory; without a report, the UI displays NOT_CONFIGURED.

## Cloudflare Tunnel + Access

Cloudflare changes its CLI/setup workflow; follow the current official [locally managed tunnel guide](https://developers.cloudflare.com/tunnel/features/locally-managed-tunnels/create-local-tunnel/) and [self-hosted Access application guide](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/). The supplied example is for cloudflared's locally managed configuration. The official Darwin arm64 binary was downloaded into the ignored `.runs/cs6120/tools` directory for local validation. `cloudflared 2026.12.0` accepted the ingress configuration. This validates syntax only; it did not log in, create a tunnel, install a service, change DNS or expose the application. Official downloads: [Cloudflare downloads](https://developers.cloudflare.com/tunnel/downloads/).

1. In your Cloudflare account, select the existing domain and create a self-hosted Access application for the exact chosen hostname. Allow only the professor and teammates' intended identities; do not use an Everyone/bypass policy. Set a short session lifetime. Review any billing or terms before accepting.
2. Authorize/install the official Cloudflare connector following the current guide, create a named tunnel, and route that hostname. Keep its credential JSON or token file private; never paste it into chat or Git.
   Once you have chosen an owned hostname and reviewed the account settings, the corresponding manual CLI sequence is:

   ```sh
   cloudflared tunnel login
   cloudflared tunnel create giim-cs6120
   cloudflared tunnel route dns giim-cs6120 YOUR_ACTUAL_HOSTNAME
   ```

   Replace the placeholder hostname; do not execute it literally. These commands change your Cloudflare account/DNS and were **not** run during preparation.

3. Copy `deploy/cs6120/cloudflared.example.yml` to a private path, replacing the tunnel UUID, absolute credential-file path, hostname, team name and application audience tag. `originRequest.access.required: true` is configured on the specific ingress rule so the connector validates the Access JWT before forwarding. The catch-all rule returns 404. Official [origin access settings](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/origin-parameters/) explain this control.
4. Set the private application environment: `CS6120_PUBLIC_DEMO=1`, `CS6120_PUBLIC_ORIGIN=https://YOUR_ACTUAL_HOSTNAME`, and the mounted `CS6120_AUTH_FILE`. Recreate only the lab API. Verify unauthenticated API requests receive 401 and protected pages redirect to the login form and a viewer cannot mutate annotations. The application adds its own per-user credentials; Cloudflare Access remains the outer identity boundary.
5. Validate then run the connector (no command below creates a billable resource automatically):

```sh
cloudflared tunnel --config /ABSOLUTE/PRIVATE/PATH/giim-tunnel.yml ingress validate
cloudflared tunnel --config /ABSOLUTE/PRIVATE/PATH/giim-tunnel.yml run
```

6. From a separate laptop/network, open `https://YOUR_ACTUAL_HOSTNAME/cs6120`. Complete Access login and the application's sign-in form. Verify an unauthorized user is denied; then test Event Lab, original citations, corpus/evaluation pages and Test Model Inference. Record actual URLs/status/timestamps without tokens. Until this is done, external access remains BLOCKED, not PASS.

Browser sign-in exchanges a password for a one-hour, HttpOnly, SameSite=Strict session cookie (Secure in public-demo mode). Passwords are never placed in localStorage. Sessions are in memory, revoked by logout or credential changes, and lost on restart. Basic authentication remains supported for scripted checks over HTTPS. `/api/v1/health` exposes only minimal liveness so Docker probes work in demo mode.

Set `CS6120_MAINTENANCE=1` and recreate the API before bulk indexing or memory-intensive verification. Inference endpoints then return an explicit 503; review/read-only pages remain available. Set it back to `0` and recreate only the API after indexing. The current private test checkout uses `candidates-v2.jsonl`, `review-v2.sqlite3` and `examples-v3.json`; configure their paths in the private override without resetting the older ledger.

All frontend API URLs are same-origin relative paths. The configured public origin makes mutation checks independent of untrusted forwarding headers. No permissive CORS is required. Classification uses short authenticated polling so a proxy need not wait for both CPU generations in one HTTP response. One worker, one active analysis, six inference submissions per minute globally and at most 32 ten-minute results are supported. Restart loses pending jobs/results; the UI reports unknown/expired jobs explicitly. Event Lab JSON export is a same-origin server attachment tied to the same job ownership and ten-minute expiry. Save results promptly. The downloaded file was verified in the in-app browser.

Only localhost:18005 is exposed by this stack. Do not publish Postgres, Qdrant management, raw Ollama, Docker sockets or ingestion/admin endpoints. Demo mode restricts the exposed application routes. Existing unrelated containers have their own network configuration and are outside this new tunnel.

The Mac, Docker, API, database/vector services, Ollama and connector must remain running, awake and connected throughout the professor's access window. Close the connector to end external availability; keep databases/volumes and evidence intact. This controlled demo has not been certified for sustained production load.

## Final configured Mac and temporary access

The completed Mac installation uses native Ollama 0.40.19, `qwen3:4b` Q4, context 16,384, batch 64 and actual Metal residency. The original CPU override is retained privately for deliberate rollback; no automatic paid fallback exists. The final corpus scan is `reports-final-indexed`; the previous partial snapshot is historical.

The owner's requested **username/password-only Quick Tunnel** is implemented and externally verified. Use [current temporary HTTPS instructions](CS6120_TEMPORARY_HTTPS.md); email addresses, DNS changes and domain purchases are not prerequisites. Existing named Tunnel + Access instructions above are the optional stable-domain path, not the active authentication mechanism.

Desktop launchers call portable repository scripts: `scripts/cs6120_start.command`, `scripts/cs6120_external.command`, and `scripts/cs6120_stop_external.command`. The local launcher checks actual native inference/GPU residency, course PostgreSQL/Qdrant/model availability and saved data/report presence. External start additionally checks protected application mode and host ports. Stopping external access preserves local services and all data. Keep the normal macOS Terminal/native Ollama session and Docker running; restricted agent sessions may be unable to create a Metal queue from scratch.

Accounts `Qida`, `Junnan`, `Dongbi`, `Karl` are provisioned privately. The owner shares separate initial credential files manually; no invitations are sent. Change/revoke through `scripts.cs6120_access` using interactive input (never CLI plaintext passwords). Local hashed auth files and initial plaintext delivery files must remain mode 0600 under ignored `.runs/cs6120`. No password is included in source or final deliverables.

Stop external access before the offline evaluation watcher or indexing. After evaluation, set the private `CS6120_EVALUATION_DIR` to the completed run and recreate only course API, retaining historical reports. Restart preview, obtain its new URL and repeat the separate-device acceptance check. The current dashboard's authored smoke results remain clearly labeled until real human-reviewed results exist.
