#!/bin/zsh
# 只有显式启动此入口才启用外网；关闭连接器后恢复本地配置。
set -euo pipefail
cd "${0:A:h:h}"
export PATH="/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
[[ ! -d .runs/cs6120/quick-tunnel-active ]] || { echo 'External preview is already active, or a stale lock requires review.'; exit 1; }
scripts/cs6120_start.command --no-browser --non-interactive
echo 'Starting authenticated HTTPS preview. Share its printed URL and individual credentials privately.'
echo 'Keep this Terminal open. Ctrl-C or the Stop GIIM CS6120 External launcher closes the tunnel.'
python3 -m scripts.cs6120_quick_tunnel --start
