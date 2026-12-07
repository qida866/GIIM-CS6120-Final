# December 7 grading operations

Grading: **4:00-7:00 PM Pacific**. Stop admitting formal evaluation work before **3:15 PM**. Leave Docker, native Ollama, the Mac and the tunnel running. Keep the Mac connected to power, with its lid open and internet connection available. Avoid software updates and configuration changes during grading.

The course deployment uses the existing `giim-event-lab` Compose project and its original PostgreSQL/Qdrant named volumes. An additional private grading override mounts the final source, approved validation examples, frozen dataset and formal output directory. The API alone was recreated; databases and the native model service were not restarted. Never use `docker compose down -v`, reseeding or database restore as an ordinary recovery step.

## One-click operation on the hosting Mac

The private final-backup directory contains:

- **Start GIIM Grading.command**: if the saved public endpoint is healthy, opens it without restarting services. Otherwise refuses recovery while evaluation is running/in-flight, checks Docker/native Ollama, starts existing databases without deleting volumes, creates a new free Quick Tunnel, updates the allowed origin and recreates only the API. Keep its Terminal window open.
- **Stop GIIM Grading.command**: refuses shutdown before 7 PM on grading day. Afterwards requests evaluation stop and waits for a clean checkpoint, then terminates only the exact course cloudflared command. It leaves local data and Docker services intact.
- **Resume Formal Evaluation.command**: after grading, checks no run/in-flight checkpoint is active, removes only the explicit STOP marker, and resumes unchanged settings with a future deadline.

Exact private paths are in the owner's delivery message/access sheet, not this repository. These scripts passed shell syntax checks. Destructive/restart branches were not exercised against the healthy grading website merely to test recovery. The previous Desktop launcher selects an earlier configuration: use the new grading launcher instead.

## Health checks

```sh
curl --fail --max-time 10 http://127.0.0.1:18005/api/v1/health
curl --fail --max-time 20 "$HTTPS_ORIGIN/api/v1/cs6120/progress"
curl --fail --max-time 20 "$HTTPS_ORIGIN/api/v1/cs6120/status"
```

Open `/cs6120` without signing in. Confirm 560/560 completed reviews, 497 approved, three rejected, and 368/129 frozen splits. `/system-status` shows service availability and sanitized model identity. A model catalog alone is not inference evidence: use **Test Model Inference** when the shared gate is free. A 429 means busy/quota, not a reason to restart databases.

## Recovery boundaries

- **Tunnel only:** first confirm localhost works. The grading launcher recovers external access and records a new URL; manually update the professor's link and submission materials. The URL is not stable and Quick Tunnels have no uptime guarantee.
- **Native Qwen:** use the existing private **Start Native Qwen.command** from a normal macOS Terminal. Restricted automation sessions previously could not initialize Metal. Raw model port 11436 remains loopback-only. No model download is needed for recovery.
- **API:** after an active evaluation finishes/checkpoints, use the prepared grading deployment command with `up -d --no-deps --no-build api`. Sessions/jobs are in memory and users may need to sign in again; existing passwords and annotations remain.
- **Database process:** inspect Docker status and restart the existing container/volume only if unavailable. Do not initialize a fresh volume or overwrite a live database. A restored backup was verified separately; actual data restoration is a last resort requiring explicit owner approval and a new backup of the current state.
- **Sleep prevention:** a `caffeinate -i -s` session was started for the grading interval. For a replacement, run `caffeinate -i -s` in a normal Terminal and leave it open. This does not protect against lid closure, power loss or network loss.

The owner confirmed anonymous Overview and Event Lab access on another physical device. Future availability from 4-7 PM cannot be proven by an earlier health check; recheck immediately before presenting.
