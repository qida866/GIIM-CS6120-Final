#!/bin/zsh
# 请求连接器安全退出；不停止数据库或删除卷。
set -euo pipefail
cd "${0:A:h:h}"
if [[ ! -d .runs/cs6120/quick-tunnel-active ]]; then
  echo 'No active preview. Local services and all data remain intact.'; exit 0
fi
touch .runs/cs6120/quick-tunnel-active/STOP
for attempt in {1..90}; do
  if [[ ! -d .runs/cs6120/quick-tunnel-active ]]; then
    echo 'External access stopped; local application restored. Databases were preserved.'; exit 0
  fi
  sleep 2
done
echo 'Stop request sent, but cleanup not confirmed. Inspect the external launcher Terminal; do not remove its lock or disable authentication.'
exit 1
