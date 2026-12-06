# Protected temporary HTTPS preview

The owner authorized a free Quick Tunnel protected by **individual GIIM username/password accounts**. Email addresses and email PINs are not required. This is application authentication; do not call it a Cloudflare Access policy. Stable named Tunnel + Access remains an optional alternative.

## Start and stop

Double-click **Start GIIM CS6120 External.command** on the hosting Mac's Desktop. It starts/validates local services and actual native Qwen GPU inference, checks account hashes and port bindings, sets protected mode, starts the official connector, sets the exact received HTTPS origin and prints the real URL. Keep its Terminal and the Mac awake. Send the URL and each person's separate credentials privately. A fresh start creates a different hostname.

The current URL is in `.runs/cs6120/quick-tunnel-active/url.txt`. The final delivery access sheet records the verified URL at delivery; the active file is authoritative after a restart. No password is encoded in a URL.

Stop with Ctrl-C in the external-launcher Terminal or **Stop GIIM CS6120 External.command**. The stop launcher writes a stop request. The helper closes the connector **before** restoring the previous local override and restarting only the course API. It preserves databases, model weights and private evidence. Do not force-kill the helper or delete its lock. If interrupted by a crash, inspect its private log and confirm the connector has stopped before restoring the saved original override.

CLI equivalents from the repository root:

```sh
python3 -m scripts.cs6120_quick_tunnel                 # preflight only
python3 -m scripts.cs6120_quick_tunnel --verify-local  # no external tunnel
scripts/cs6120_external.command                      # starts HTTPS preview
scripts/cs6120_stop_external.command                 # safe stop
```

## Protection

Only loopback FastAPI port 18005 is forwarded. Course PostgreSQL, Qdrant and CPU Ollama have no host-published ports; native Ollama is loopback-only at 11436. Raw model routes, database/vector administration, docs and unrelated GIIM APIs are not public demo routes. Minimal `/api/v1/health` exposes liveness only.

Course pages and data/inference APIs require login. Session cookies are one-hour Secure, HttpOnly and SameSite=Strict. Credentials are PBKDF2 hashes in a private file; changing/revoking an account invalidates its sessions. Origin/content-type checks protect writes; request-size limits, global login/access quotas, inference quotas and single-analysis locking bound resource use. Karl cannot access annotation APIs. Teammates cannot adjudicate; Qida can. Global quotas intentionally favor a small supervised demo and may cause 429 responses under concurrent usage.

Private requirements: `access.json`, `override.json`, `cloudflare-access-plan.json` with `"authentication":"application"`, native models and official `tools/cloudflared`, all under ignored `.runs/cs6120`. No account invitations are sent. Plaintext initial passwords are in mode-0600 per-user delivery files; share individually and revoke/rotate with the access CLI when needed. Do not copy those files to deliverables or source control.

## Verification boundary

The final evidence includes real HTTPS anonymous denial, individual logins, role checks, secure cookie flags, forbidden internal routes, cross-origin rejection, actual Qwen probe and a real paired comparison. This verifies the public network path from the host, not physical access from another laptop. A teammate/professor must still open the URL from a separate laptop/network, sign in, run a comparison and model probe, and report the time/outcome. Never mark that manual acceptance test complete without their observation.

Do not run offline evaluation or corpus indexing while external users are active. Stop the preview first, run the evaluation watcher, then restart the preview and share the new URL. Local model and API restarts invalidate in-memory jobs/sessions; save results beforehand.

## Availability and optional stable deployment

[Cloudflare's Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) describes temporary URLs without a domain/account requirement and positions them for testing/development. They are not durable production hosting. No domain, paid resource or cloud VM was purchased. Sleep, network loss or process exit stops availability.

A stable URL is optional: choose an owned domain, verify registration/renewal price, obtain owner approval before any purchase, configure Cloudflare DNS and a named Tunnel plus Access allowlist. The existing stable configuration is in `deploy/cs6120/`; follow `CS6120_DEPLOYMENT.md`. Domain cost depends on the exact name/TLD and renewal term; no unverified price is quoted and no purchase is authorized.
