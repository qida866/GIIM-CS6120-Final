# December 7 formal evaluation recovery

## Cause and preserved evidence

The original evaluator exited on an HTTPS TLS/socket timeout while polling pair 82.
It was not actively retrying and no longer held `.running`. API logs show that the
comparison completed in 16.20 seconds. Job results are retained for ten minutes;
the later authenticated recovery GET returned 404. Its output could not be recovered.
No claim about that expired prediction's correctness is made.

All original 81 pairs / 162 predictions, including three RAG citation failures, were
copied privately and remain a byte-identical prefix. The original in-flight marker was
archived; pair 82 was re-executed because it had no saved outcome, not because of its
quality. The frozen configuration is byte-identical. No annotation was modified.

## Services and bottlenecks

PostgreSQL remained online with 14,887 news rows and no observed database-lock wait.
Qdrant and the loaded BGE-M3 encoder were available. Docker services were healthy;
observed API memory was about 2.50 GiB and Qdrant 401 MiB. Idle container CPU use
was low, so those observations do not establish peak resource demand. macOS VM
counters reported zero cumulative swap-ins/outs. Some host process/resource queries
were restricted; complete CPU/GPU profiling is not claimed.

Native Qwen had unloaded after the stalled run exceeded its unchanged 300-second
keep-alive. The resumed real comparison loaded it normally. Runtime again reported
5,001,361,489 resident bytes, all in reported GPU memory, with context 16,384 and
the original digest. No service or model configuration was restarted or changed.

Before interruption, mean inter-pair wall time was **31.08 seconds** (median 30.06).
Mean reported non-RAG and RAG totals were **3.74 and 15.97 seconds**. The ten-second
cooldown plus polling/transport overhead explains most of the throughput gap.
The two totals each include the shared encoding time, so their sum is not an exact
measurement of unique pair work. Mean encoding was 0.51 seconds and RAG retrieval
11.38 seconds. Retrieval includes Qdrant queries, payload processing, near-duplicate
checks and context construction; it is not a vector-query-only benchmark. Synchronous
text comparison can also delay request handling. No production profiler was inserted.

## Applied operational changes

The new `scripts/cs6120_resume_evaluation.py` began at **1:12 PM Pacific**:

- Authenticate to the same API over loopback, retaining its configured HTTPS Origin.
- Reuse the HTTP connection; retry transient GET failures at most three attempts.
- Poll each second and remove the ten-second cooldown. Keep one paired job at a time.
- Preserve ambiguous POST markers rather than blindly resubmit. Definite 429
  rejections use bounded waits; capacity and inference limits remain enforced.
- Preserve fsynced paired predictions, exclusive runner locking, stop markers and
  the six-minute deadline reserve. Check frozen identities before each pair.
- Record transport errors, attempt IDs, expired jobs, wall time and runner hashes
  privately. Preserve the initial recovery runner source alongside its recorded hash.

No serving code changed. The implementation already encodes each pair once for both
modes, uses a 32-entry article encoding cache, retains BGE-M3 weights, pools database
connections and reuses the Qdrant client. It already appends/fsyncs both predictions
together. Changing embedding/retrieval caches or batching mid-study would change
serving-code identity and timing; those changes were deliberately not applied.
Inference concurrency remains one. Parallel jobs would contend for shared resources,
violate the existing gate and complicate the comparison.

## Measurement interpretation and completion

After the first nine resumed pairs, mean runner wall time was **18.49 seconds**,
compared with the earlier 31.08-second mean: approximately 40.5% less elapsed time
per pair, or 1.68 times the throughput. These are different article subsets and an
early operational sample, not a controlled model speedup. At 1:15 PM, this suggested
completion near 2:41 PM if sustained. Later progress and ETA must use fresh samples.

The [dated recovery performance export](cs6120-evidence/evaluation-recovery-performance.json)
also measures elapsed time from recovery start through the last recorded pair, including
intermediate pauses. Around 1:43 PM this was approximately **19.93 seconds per pair**,
projecting completion near **2:47 PM** if sustained. That inclusive measure is preferable
for scheduling; use its sample count and timestamp rather than treating an ETA as a promise.

Prompts, temperature, model/digest, context, seed, output limit, retrieval parameters,
corpus, labels and fixed mode order remain unchanged. Cache warmth, transport phase,
host contention and the expired-output repeat are explicit limitations. Server timing
does not include inter-pair waits or network time. Do not present pooled latency as
a controlled RAG-versus-non-RAG speed comparison.

The dashboard reads the real append-only predictions and refreshes automatically.
Publication uses only sanitized aggregates. Completion means 368 paired records,
not 368 correct answers. Retain all failures. Stop admission by 3:09 PM and preserve
the checkpoint by 3:15 PM for the 4 PM grading period, even if the study is partial.

## Local verification

Targeted tests cover bounded read retries/exhaustion, no retry of ambiguous writes,
expired-job detection, definite 429 handling, deadline admission, duplicate/partial/
relabeled records, model/code drift and retention of rejected citations. Run:

```sh
python3 -m unittest discover -s tests -p test_cs6120_resume_evaluation.py -v
```

The existing runner and submission regressions are also run in the isolated test
container: **29 passed**, including 11 new recovery tests. Changed Python files passed
Ruff. No full model benchmark or new prediction is generated by these tests.

A private bounded guard watches the active runner without competing for its lock.
If it exits before the deadline, the guard permits at most five sequential continuation
attempts using this same recovery driver; an ambiguous POST marker stops the guard.
It never deletes a running lock, restarts services or changes the frozen protocol.

## Verified completion

The run finished **December 7 at 2:48:51 PM Pacific**, before the 3:15 PM cutoff.
All 368 pairs / 736 outcomes match the frozen test IDs and labels, with no duplicates
or pending job. The original 81-pair prefix and protocol file remain byte-identical.
The runner and bounded supervisor exited normally. Across 287 resumed pairs, total
elapsed time including pauses averaged **20.24 seconds per pair**, versus 31.08
seconds between original records (approximately 35% less wall time per pair).
Different subsets and cache/transport phases prevent a controlled speedup claim.
The completed report records 14 rejected RAG citation outputs and zero non-RAG
failures. None were deleted or changed. Final report regression checks: **30 passed**.
