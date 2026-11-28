#!/usr/bin/env bash
# 检查 PaperOrchestra 安装是否完整
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

ok()   { echo "  [OK]   $*"; }
bad()  { echo "  [FAIL] $*"; }
warn() { echo "  [WARN] $*"; }

echo "== Python 环境 =="
if [[ -x .venv/bin/python ]]; then
  "$ROOT/.venv/bin/python" -V
  ok "虚拟环境 .venv"
else
  bad "缺少 .venv（运行 uv venv --python 3.11 .venv）"
fi

echo "== Python 依赖 =="
if .venv/bin/python - <<'PY' >/dev/null 2>&1
import openai, google.genai, fitz, pymupdf4llm, streamlit, cv2, matplotlib, pydantic, thefuzz
PY
then
  ok "依赖可导入"
else
  bad "依赖缺失，运行: uv pip install --python .venv/bin/python -r requirements.txt"
fi

echo "== LaTeX =="
export PATH="$HOME/.TinyTeX/bin/x86_64-linux:$PATH"
if command -v pdflatex >/dev/null 2>&1; then
  ok "pdflatex: $(command -v pdflatex)"
  pdflatex --version | head -1
else
  bad "未找到 pdflatex"
fi
if command -v bibtex >/dev/null 2>&1; then
  ok "bibtex: $(command -v bibtex)"
else
  bad "未找到 bibtex"
fi

echo "== API Key =="
key_found=0
if grep -qE '^OPENCODE_API_KEY=.+' .env 2>/dev/null || [[ -n "${OPENCODE_API_KEY:-}" ]]; then ok "OPENCODE_API_KEY (OpenCode Go)"; key_found=1; fi
if grep -qE '^GEMINI_API_KEY=.+' .env 2>/dev/null || [[ -n "${GEMINI_API_KEY:-}" ]]; then ok "GEMINI_API_KEY"; key_found=1; fi
if grep -qE '^VERTEX_AI_PROJECT=.+' .env 2>/dev/null || [[ -n "${VERTEX_AI_PROJECT:-}" ]]; then ok "VERTEX_AI_PROJECT"; key_found=1; fi
if grep -qE '^OPENAI_API_KEY=.+' .env 2>/dev/null || [[ -n "${OPENAI_API_KEY:-}" ]]; then ok "OPENAI_API_KEY"; key_found=1; fi
[[ $key_found -eq 0 ]] && bad "没有配置任何 LLM key，请编辑 .env"

if grep -qE '^SEMANTIC_SCHOLAR_API_KEY=.+' .env 2>/dev/null; then
  ok "SEMANTIC_SCHOLAR_API_KEY"
else
  warn "未配置 SEMANTIC_SCHOLAR_API_KEY（可选，但容易被限流）"
fi

echo "== 模板 =="
for t in cvpr2025 iclr2025; do
  [[ -f "templates/$t/template.tex" ]] && ok "templates/$t" || bad "templates/$t"
done

echo
echo "检查完成。"
