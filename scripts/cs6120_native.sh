#!/bin/bash
# 启动本机回环 Ollama；不下载模型，不改变其他 Ollama 实例。
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD/.runs/cs6120/native-ollama"
[[ -x "$root/ollama" && -d "$root/models" ]] || {
  echo 'Official native runtime and model cache are missing; follow CS6120_DEPLOYMENT.md.'; exit 1;
}
version() { curl -fsS --max-time 2 http://127.0.0.1:11436/api/version; }
if ! version >/dev/null 2>&1; then
  export OLLAMA_HOST=127.0.0.1:11436 OLLAMA_MODELS="$root/models"
  export OLLAMA_NO_CLOUD=1 OLLAMA_NOHISTORY=1 OLLAMA_NOPRUNE=1
  export OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_MAX_QUEUE=2
  export LLAMA_ARG_CACHE_RAM=0
  nohup "$root/ollama" serve >> "$root/launcher-server.log" 2>&1 </dev/null &
  echo "$!" > "$root/launcher-server.pid"
fi
for attempt in {1..30}; do
  if version > "$root/launcher-version.json" 2>/dev/null; then
    python3 - "$root/launcher-version.json" <<'PY'
import json, sys
assert json.load(open(sys.argv[1]))['version'] == '0.40.19', 'Native runtime version changed; revalidate before use'
PY
    echo 'Private native Ollama available at loopback port 11436.'
    exit 0
  fi
  sleep 1
done
echo 'Native Ollama failed to start; review its private log. Existing data is unchanged.'
exit 1
