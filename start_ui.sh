#!/usr/bin/env bash
# 启动 PaperOrchestra 的 Streamlit 网页界面
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

export PATH="$HOME/.TinyTeX/bin/x86_64-linux:$PATH"

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8501}"

echo "启动 PaperOrchestra Web UI: http://${HOST}:${PORT}"
echo "如果本机是远程服务器，请在本地终端做端口转发："
echo "  ssh -L ${PORT}:127.0.0.1:${PORT} <user>@<server>"
echo

exec "$ROOT/.venv/bin/streamlit" run frontend/app.py \
  --server.address "$HOST" \
  --server.port "$PORT" \
  --server.headless true
