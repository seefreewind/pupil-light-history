# Pupil-Light-History v1.0.1

Version 1.0.1: https://doi.org/10.5281/zenodo.24625482. GitHub release: https://github.com/seefreewind/pupil-light-history/releases/tag/v1.0.1. Historical v1.0.0 remains archived at https://doi.org/10.5281/zenodo.24622095. Original public README is retained in README_V1_RELEASE.md. Scientific inputs, original model functions and archived outputs are unchanged.

## Standalone frozen primary reproduction

Use Python 3.14 and the pinned numerical dependencies (a working Python numerical environment is required):

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-primary.txt
python verify_inputs.py
python -I reproduce_primary.py --output primary_reproduced
python -I compare_primary.py --output primary_reproduced
```

Run from any working directory by giving the script's path; input paths resolve relative to the script, and output is relative to the current working directory. The output directory must not already exist. Models and bootstrap use original frozen inputs and rules. No reports, fulltext papers, DOCX or private administrative documents are needed. Failures stop without dropping rows or changing models. Numerical tolerances are fixed in PRIMARY_REPRODUCTION_TOLERANCE.json before execution. Comparison uses the public archived OOF and keyed joins, never row position.

Only primary60 and its main directional matched set are rerun here. Original runner, other analysis archives and historical scripts remain available; some plotting scripts need path adaptation. Manuscript regeneration is unavailable. This is reproduction of frozen analysis, not a new scientific comparison or external validation.

Software dependencies are installed separately; processed data and all evaluation inputs are packaged. Data/code licence scopes are given in NOTICE.md. The archive contains code and data with separate licence scopes. This manually archived release does not enable automatic GitHub–Zenodo synchronization.
