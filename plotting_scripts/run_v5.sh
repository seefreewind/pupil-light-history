#!/bin/zsh
set -eu
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
V5_DIR="$(dirname -- "$SCRIPT_DIR")"
RUNTIME_PY='/Users/zy/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'
RUNTIME_NODE='/Users/zy/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
RENDER='/Users/zy/.codex/plugins/cache/openai-primary-runtime/documents/26.1123.11515/skills/documents/render_docx.py'
export OPENBLAS_NUM_THREADS=1
if [[ ! -e "$V5_DIR/node_modules" ]]; then
  ln -s '/Users/zy/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules' "$V5_DIR/node_modules"
fi
"$RUNTIME_PY" "$SCRIPT_DIR/prepare.py"
"$RUNTIME_PY" "$SCRIPT_DIR/figures.py"
"$RUNTIME_PY" "$SCRIPT_DIR/documents.py"
"$RUNTIME_NODE" "$SCRIPT_DIR/workbooks.mjs"
"$RUNTIME_PY" "$RENDER" "$V5_DIR/BENV_V5_Figures_Tables_Revised_Manuscript.docx" --output_dir "$V5_DIR/qa/manuscript_final" --emit_pdf
"$RUNTIME_PY" "$RENDER" "$V5_DIR/BENV_V5_Main_Tables.docx" --output_dir "$V5_DIR/qa/main_tables" --emit_pdf
"$RUNTIME_PY" "$RENDER" "$V5_DIR/BENV_V5_Figure_Legends.docx" --output_dir "$V5_DIR/qa/figure_legends" --emit_pdf
"$RUNTIME_PY" "$SCRIPT_DIR/audit.py"
"$RUNTIME_PY" "$SCRIPT_DIR/package.py"
