#!/bin/zsh
# 本机课程启动器：保留现有卷与配置，不下载模型、不启动公共隧道。
set -eu
set -o pipefail
export PATH="/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
GIIM_PROJECT="${0:A:h:h}"
GIIM_OPEN_BROWSER=1
GIIM_INTERACTIVE=1
for GIIM_ARG in "$@"; do
  case "$GIIM_ARG" in
    --no-browser) GIIM_OPEN_BROWSER=0 ;;
    --non-interactive) GIIM_INTERACTIVE=0 ;;
    *) print -u2 -- "Unknown option: $GIIM_ARG"; exit 2 ;;
  esac
done
trap 'GIIM_EXIT=$?; if (( GIIM_EXIT != 0 )); then print -u2 -- "GIIM startup did not finish. Existing data was preserved. Review the error above."; if [[ -t 0 && "$GIIM_INTERACTIVE" == 1 ]]; then read -r "?Press Return to close..."; fi; fi' EXIT
cd "$GIIM_PROJECT"
for GIIM_REQUIRED in compose.event-lab.yml compose.event-lab.cpu.yml .runs/cs6120/override.json .runs/event-lab-upgrade/compose.env .runs/cs6120/corpus.jsonl .runs/cs6120/review-v2.sqlite3 .runs/cs6120/reports/corpus_statistics.json; do
  [[ -f "$GIIM_REQUIRED" ]] || { print -u2 -- "Required local file is missing: $GIIM_REQUIRED"; exit 1; }
done
command -v docker >/dev/null || { print -u2 -- 'Docker Desktop is required.'; exit 1; }
if ! docker info >/dev/null 2>&1; then
  print -- 'Starting Docker Desktop. This may take a few minutes...'
  /usr/bin/open -a /Applications/Docker.app
  GIIM_DOCKER_READY=0
  for GIIM_TRY in {1..90}; do
    if docker info >/dev/null 2>&1; then GIIM_DOCKER_READY=1; break; fi
    sleep 2
  done
  (( GIIM_DOCKER_READY == 1 )) || { print -u2 -- 'Docker is not ready. Complete any Docker Desktop setup prompts, then run this launcher again.'; exit 1; }
fi
GIIM_COMPOSE=(docker compose -p giim-event-lab -f compose.event-lab.yml -f compose.event-lab.cpu.yml -f .runs/cs6120/override.json --env-file .runs/event-lab-upgrade/compose.env)
if [[ -f .runs/cs6120/metal.enabled ]]; then bash scripts/cs6120_native.sh; fi
print -- 'Starting CS6120 PostgreSQL, Qdrant, Ollama and FastAPI...'
"${GIIM_COMPOSE[@]}" up -d --no-build --pull never --wait --wait-timeout 180 postgres qdrant ollama api
if [[ -f .runs/cs6120/metal.enabled ]]; then
  python3 - <<'GPU'
import json, urllib.request
base='http://127.0.0.1:11436'
request=urllib.request.Request(base+'/api/chat', data=json.dumps({'model':'qwen3:4b','messages':[{'role':'user','content':'Reply OK.'}],'think':False,'stream':False,'keep_alive':300,'options':{'num_ctx':16384,'num_predict':8,'temperature':0,'seed':42}}).encode(), headers={'Content-Type':'application/json'})
with urllib.request.urlopen(request, timeout=150) as response: json.load(response)
with urllib.request.urlopen(base+'/api/ps', timeout=10) as response: models=json.load(response)['models']
active=next(m for m in models if m['name']=='qwen3:4b')
assert active.get('size_vram',0)>0, 'GPU residency not verified; inspect native runtime before demonstration'
print('Actual Qwen inference and GPU residency verified.')
GPU
fi
# 使用运行中的实际服务检查数据库、向量库、模型目录和课程数据，不执行生成。
"${GIIM_COMPOSE[@]}" exec -T api python - <<'PY'
import json, base64
from pathlib import Path
import urllib.request
client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def get(route):
    headers = {}
    credential = Path('/app/.runs/event-lab/cs6120/Qida-reviewer-credentials.txt')
    if credential.exists():
        values = dict(line.split(':', 1) for line in credential.read_text().splitlines() if ':' in line)
        token = base64.b64encode((values['Username'].strip() + ':' + values['Password'].strip()).encode()).decode()
        headers['Authorization'] = 'Basic ' + token
    request = urllib.request.Request('http://127.0.0.1:8000/api/v1/' + route, headers=headers)
    with client.open(request, timeout=20) as response:
        return json.load(response)
status = get('cs6120/status')
assert status['postgresql'] == status['qdrant'] == 'ONLINE', 'Database/vector service unavailable'
assert status['ollama']['state'] == 'REACHABLE', 'Configured local Qwen model is unavailable'
assert not status['maintenance'], 'Inference maintenance is enabled; indexing may still be running'
corpus = get('cs6120/corpus')
assert corpus.get('target_reached'), 'Verified corpus report is missing or below target'
assert sum(corpus.get('annotation_counts', {}).values()) >= 500, 'Candidate review ledger is unavailable'
evaluation = get('cs6120/evaluation')
assert evaluation.get('modes'), 'Recorded evaluation output is unavailable'
print('Actual PostgreSQL / Qdrant / Ollama connections: OK')
print('Local model:', status['ollama']['active_model']['name'])
print('Verified corpus snapshot:', corpus['unique_real_indexed_articles'], 'unique indexed articles')
print('Evaluation: recorded historical authored smoke results, not a completed human-reviewed study.')
PY
print -- '
GIIM CS6120 is ready:'
print -- '  Overview:      http://127.0.0.1:18005/cs6120'
print -- '  Event Lab:     http://127.0.0.1:18005/event-lab'
print -- '  Corpus:        http://127.0.0.1:18005/corpus'
print -- '  Annotation:    http://127.0.0.1:18005/annotation'
print -- '  Evaluation:    http://127.0.0.1:18005/evaluation'
print -- '  System status: http://127.0.0.1:18005/system-status'
if (( GIIM_OPEN_BROWSER == 1 )); then
  /usr/bin/open -a '/Applications/Google Chrome.app' 'http://127.0.0.1:18005/cs6120'
fi
# 首次交互启动可由用户自行设置密码；不生成、显示或保存明文密码。
if "${GIIM_COMPOSE[@]}" exec -T api python - <<'PY'
import json, os
from pathlib import Path
path = Path(os.environ['CS6120_AUTH_FILE'])
raise SystemExit(0 if not path.exists() or not json.loads(path.read_text()) else 1)
PY
then
  print -- '\nAnnotation and Test Model Inference require a private course account.'
  if [[ -t 0 && "$GIIM_INTERACTIVE" == 1 ]]; then
    read -r 'GIIM_SETUP?Create your local reviewer account now? [y/N] '
    if [[ "$GIIM_SETUP" == [yY] ]]; then
      "${GIIM_COMPOSE[@]}" exec api python -m scripts.cs6120_access --file /app/.runs/event-lab/cs6120/access.json --user local-reviewer --role reviewer
      print -- 'Account created. Sign in as local-reviewer with the password you just chose.'
    fi
  else
    print -- 'Double-click this launcher in Terminal to optionally create your reviewer account.'
  fi
fi
print -- '\nServices continue running after this Terminal window closes. Keep Docker and the Mac running.'
if [[ -t 0 && "$GIIM_INTERACTIVE" == 1 ]]; then read -r '?Press Return to close...'; fi
