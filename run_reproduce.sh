#!/bin/zsh
set -euo pipefail
cd -- "${0:A:h}"
PY="${V2_PYTHON:-/Users/zy/.codex/tools/scientific-python/bin/python}"
[[ -x "$PY" ]] || PY=python3
RS="${V2_RSCRIPT:-/Users/zy/.local/bin/Rscript}"
[[ -x "$RS" ]] || RS=Rscript
"$PY" -B verify_inputs.py
mkdir -p rerun/results rerun/logs
export V2_OUTPUT_DIR="$PWD/rerun/results"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
VV="$PWD/project/manuscript/Building_and_Environment_V2"
cp "$VV/results/V2_AUTHORIZATION_AND_PROTOCOL.json" "$V2_OUTPUT_DIR/"
"$PY" -B "$VV/src/refit_bootstrap.py" > rerun/logs/refit.log 2>&1
"$RS" "$VV/src/bounded_baseline.R" "$VV" "$V2_OUTPUT_DIR" > rerun/logs/bounded.log 2>&1
"$PY" -B "$VV/src/descriptive_and_baseline.py" > rerun/logs/descriptive.log 2>&1
"$PY" -B compare_reproduction.py
