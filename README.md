# Pupil-Light-History

Reproducible analyses of temporal light context and pupil diameter prediction in a public wearable cohort. The repository name and archive creator identify the project, independently of any journal.

## Scientific scope

The primary evaluation uses 83 participants and 9,338 fixed observations, with the original ten participant folds. Participant-equal MAE: M0 0.6375295915, MH 0.5288762296, M1 0.5084878453 mm. M0 minus M1: 0.1290417462 mm; fixed-OOF conditional 95% percentile interval: 0.1088050971–0.1496708080 mm. Historical averaging is competitive. Post hoc analyses do not replace the original primary estimand. These are same-cohort held-out-person comparisons, not independent external validation or causal evidence.

## Contents and use

`project/` preserves the relative scientific input layout, frozen indices, archived out-of-fold predictions, primary and supplementary numerical results, Python/R analysis code, and licensed R baseline functions. `figure_source_data/` and `plotting_scripts/` retain plotting data and the original plotting scripts. Some earlier-stage and plotting scripts retain historical absolute paths; they are provided for review and require path adaptation. This archive does not claim portable one-command regeneration of every historical analysis or manuscript asset.

For an input audit run `python verify_inputs.py`. To replay the previously completed revision refits (1,000 frequency-weighted participant bootstrap refits), bounded baseline and descriptive checks, install `requirements-scientific.txt`, R with nloptr and numDeriv, then run `zsh run_reproduce.sh`. Set V2_PYTHON and V2_RSCRIPT to your interpreters. Outputs are separate in ignored `rerun/`. The archived original script defaults are retained; no frozen input is rebuilt. `compare_reproduction.py` checks the replay against the archived full-precision results. The runner does not rebuild Phase 0 or redefine models. Python 3.14 and R 4.4.3 were the recorded scientific runtimes.

Manuscript DOCX files, correspondence, private administrative confirmations, publication PDFs, the CIE standard, literature fulltexts/extracts, raw eye images/spectra and unlicensed third-party notebooks are excluded. This release was curated from the local scientific archive; its checksum inventory covers the files actually distributed, not omitted local files. Public source data reuse is described in NOTICE.md; participant identifiers are those in the publicly released source.

## Attribution and licensing

Processed source table: Rafael Lazar and Manuel Spitschan, figshare v3, https://doi.org/10.6084/m9.figshare.24230848.v3 (CC BY 4.0). Distinct raw archive: https://doi.org/10.6084/m9.figshare.28176839.v1. Original R model code: https://github.com/tscnlab/Spitschan_OphthalmicPhysiolOpt_2026, retained with its MIT license and notice. Original project software is MIT; source and derived numeric data are CC BY 4.0, as detailed in NOTICE.md. The Zenodo creator is the collective project name Pupil-Light-History.

Zenodo v1.0.0 archive: https://doi.org/10.5281/zenodo.24622095. The archived ZIP matches the GitHub release asset (MD5 84c4ea12189b57cf46716e0e21d3c147). This version was archived manually; automatic preservation of future GitHub releases is not enabled. The immutable archive preserves the original release snapshot; GitHub subsequently adds DOI citation metadata. Scientific input and result files are unchanged. GitHub and Zenodo archival do not constitute journal submission.
