#!/usr/bin/env bash
# PaperOrchestra 命令行入口
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

usage() {
  cat <<'EOF'
用法:
  ./run_paper.sh <原料目录> [输出目录] [模板] [是否画图]

参数:
  原料目录    必填。目录内需包含 idea_sparse.md、experimental_log.md，
              可选 figures/info.json 与图片。
  输出目录    可选。默认生成 ./paper_output_<时间戳>/
  模板        可选。cvpr2025（默认）或 iclr2025，也可以传模板目录的路径。
  是否画图    可选。true / false（默认 false）。true 会调用绘图 agent 生成图，
              需要可用的图像模型额度。

示例:
  ./run_paper.sh examples/raw_materials_demo
  ./run_paper.sh ~/my_paper/raw_materials ~/my_paper/output cvpr2025 true

可用环境变量（都可选）:
  WRITER_MODEL     写作/文献 agent 的模型，默认 gemini-3.1-pro-preview
  REFLECTION_MODEL 反思 agent 的模型，默认同 WRITER_MODEL
  PLOTTING_MODEL   绘图 agent 的模型
  IMAGE_MODEL      图像生成模型，默认 gemini-3-pro-image-preview
  RESEARCH_CUTOFF  文献截止时间，格式 YYYY-MM

使用 OpenCode Go 套餐（只需 OPENCODE_API_KEY）:
  WRITER_MODEL=opencode-go/kimi-k3.1-pro \
  REFLECTION_MODEL=opencode-go/kimi-k3.1-pro \
  ./run_paper.sh <原料目录> [输出目录] [模板]
EOF
}

if [[ $# -lt 1 || "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  [[ $# -lt 1 ]] && exit 1 || exit 0
fi

RAW_DIR="$(realpath "$1")"
OUT_DIR="${2:-}"
TEMPLATE="${3:-cvpr2025}"
USE_PLOTTING="${4:-false}"

if [[ ! -d "$RAW_DIR" ]]; then
  echo "错误: 原料目录不存在: $RAW_DIR" >&2
  exit 1
fi
if [[ ! -f "$RAW_DIR/idea_sparse.md" ]]; then
  echo "错误: 缺少 $RAW_DIR/idea_sparse.md" >&2
  exit 1
fi
if [[ ! -f "$RAW_DIR/experimental_log.md" ]]; then
  echo "错误: 缺少 $RAW_DIR/experimental_log.md" >&2
  exit 1
fi

if [[ -d "$TEMPLATE" ]]; then
  TEMPLATE_DIR="$(realpath "$TEMPLATE")"
elif [[ -d "$ROOT/templates/$TEMPLATE" ]]; then
  TEMPLATE_DIR="$ROOT/templates/$TEMPLATE"
else
  echo "错误: 找不到模板 '$TEMPLATE'（可用: cvpr2025, iclr2025）" >&2
  exit 1
fi

# 让 pipeline 里的 pdflatex / bibtex 可用（TinyTeX 用户级安装）
export PATH="$HOME/.TinyTeX/bin/x86_64-linux:$PATH"

if ! command -v pdflatex >/dev/null 2>&1; then
  echo "警告: 未找到 pdflatex，LaTeX 编译会失败。安装方法见 使用说明.md。" >&2
fi

# 简单的 key 检查（.env 或当前 shell 环境变量均可）
has_key() {
  local name="$1"
  grep -qE "^${name}=.+" "$ROOT/.env" 2>/dev/null || [[ -n "${!name:-}" ]]
}

if ! has_key GEMINI_API_KEY && ! has_key VERTEX_AI_PROJECT \
   && ! has_key OPENAI_API_KEY && ! has_key OPENCODE_API_KEY; then
  echo "警告: .env 里还没有填写任何 LLM API key，运行时大概率会失败。" >&2
  echo "      请编辑 $ROOT/.env，见 使用说明.md。" >&2
fi

# 只配置了 OpenCode Go 时，默认整套流程都走 Go，省去手写模型名。
if [[ -z "${WRITER_MODEL:-}" ]] && has_key OPENCODE_API_KEY \
   && ! has_key GEMINI_API_KEY && ! has_key VERTEX_AI_PROJECT \
   && ! has_key OPENAI_API_KEY; then
  WRITER_MODEL="opencode-go/kimi-k3.1-pro"
  echo "检测到仅配置 OpenCode Go，写作模型默认使用: $WRITER_MODEL"
fi
if [[ -n "${WRITER_MODEL:-}" && -z "${REFLECTION_MODEL:-}" ]]; then
  REFLECTION_MODEL="$WRITER_MODEL"
fi

if [[ "$USE_PLOTTING" == "true" ]] && ! has_key GEMINI_API_KEY \
   && ! has_key VERTEX_AI_PROJECT; then
  echo "警告: 自动画图需要 Gemini/Vertex 的图像生成额度，OpenCode Go 不提供图像生成。" >&2
  echo "      建议改用自备图片（figures/）或把第 4 个参数设为 false。" >&2
fi

ARGS=(
  --raw_materials_dir "$RAW_DIR"
  --latex_template_dir "$TEMPLATE_DIR"
  --use_plotting "$USE_PLOTTING"
)

if [[ -n "$OUT_DIR" ]]; then ARGS+=(--output_dir "$OUT_DIR"); fi
if [[ -n "${WRITER_MODEL:-}" ]]; then ARGS+=(--writer_model_name "$WRITER_MODEL"); fi
if [[ -n "${REFLECTION_MODEL:-}" ]]; then ARGS+=(--reflection_model_name "$REFLECTION_MODEL"); fi
if [[ -n "${PLOTTING_MODEL:-}" ]]; then ARGS+=(--plotting_model_name "$PLOTTING_MODEL"); fi
if [[ -n "${IMAGE_MODEL:-}" ]]; then ARGS+=(--image_model_name "$IMAGE_MODEL"); fi
if [[ -n "${RESEARCH_CUTOFF:-}" ]]; then ARGS+=(--research_cutoff "$RESEARCH_CUTOFF"); fi

echo "项目目录: $ROOT"
echo "原料目录: $RAW_DIR"
echo "模板目录: $TEMPLATE_DIR"
echo "画图模式: $USE_PLOTTING"
echo

exec "$ROOT/.venv/bin/python" paper_writing_cli.py "${ARGS[@]}"
