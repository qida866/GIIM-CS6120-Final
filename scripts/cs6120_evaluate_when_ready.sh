#!/bin/bash
# 等待人工复核终态，冻结快照，串行评估；退出时恢复原 API。
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# -eq 1 ]] || { echo 'Usage: bash scripts/cs6120_evaluate_when_ready.sh PRIVATE_RUN_NAME'; exit 2; }
[[ "$1" =~ ^[a-zA-Z0-9_-]+$ ]] || { echo 'Use a simple run name'; exit 2; }
mkdir -p ".runs/cs6120/acceptance-$1"
watch_lock=".runs/cs6120/acceptance-$1/.watching"
mkdir "$watch_lock" || { echo 'Watcher already active, or stale lock needs manual review.'; exit 1; }
api_stopped=0
cleanup() {
  if [[ "$api_stopped" == 1 ]]; then "${lab[@]}" up -d --no-build --pull never api; fi
  rmdir "$watch_lock"
}
trap cleanup EXIT
lab=(docker compose -p giim-event-lab -f compose.event-lab.yml -f compose.event-lab.cpu.yml
     -f .runs/cs6120/override.json --env-file .runs/event-lab-upgrade/compose.env)
[[ -f .runs/cs6120/frozen-protocol.json ]] || { echo "Freeze the final development protocol first; see CS6120_EVALUATION.md"; exit 1; }
root=/app/.runs/event-lab/cs6120
frozen="$root/acceptance-$1/frozen"
output="$root/acceptance-$1/evaluation"
echo 'Waiting for all 500 candidates to be reviewed, with at least 300 approved.'
while true; do
  code=0
  "${lab[@]}" exec -T api python -m scripts.cs6120_acceptance freeze \
    --database "$root/review-v2.sqlite3" --corpus "$root/corpus.jsonl" --output "$frozen" || code=$?
  [[ $code == 0 ]] && break
  [[ $code == 75 ]] || exit "$code"
  sleep 30
done
echo 'Human review gate passed. Stopping only the course API during offline evaluation.'
api_stopped=1
"${lab[@]}" stop api
resume=()
[[ ! -f ".runs/cs6120/acceptance-$1/evaluation/evaluation_config.json" ]] || resume=(--resume)
"${lab[@]}" run --rm -T --no-deps -e OLLAMA_KEEP_ALIVE_SECONDS=0 -e CS6120_FROZEN_PROTOCOL="$root/frozen-protocol.json" api python -m scripts.event_lab evaluate \
  --dataset "$frozen/reviewed.jsonl" --output "$output" --model qwen3:4b \
  --split test --top-k 3 --modes LLM_WITHOUT_RAG LLM_WITH_RAG --include-undated "${resume[@]}"
echo 'Evaluation finished. Inspect errors and frozen provenance before presenting metrics.'
