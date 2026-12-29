# Iteration Log — P02 (`conformal-vs-bootstrap-vs-quantile-uq-lab--g5e3--p02`)

- **V0 (Topic Claim & Research)**: Claimed `P02` on `lab/coordination` (`20261230-g5e3`), verified zero overlap with all 64 prior projects (Batches 1–4) and `codex-random`, and collected >=3 verified references in `_lab/batches/20261230-g5e3/candidates.md`.
- **V1 (Functional Build & Initial Verification)**: Implemented `src/run_benchmark.py`, automated test suite, and initial benchmark/demo outputs; passed V1 automated tests.
- **V2 (Adversarial Review & Remediation)**: Addressed all HIGH/MEDIUM findings from 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples):
- Replaced normal-approximation placeholder with a genuine 60-resample ResidualBootstrapRegressor.
- Added Tibshirani WeightedConformalRegressor for in-support Beta(3, 1.2) covariate shift.
- Fixed finite_sample_quantile to return +inf when ceil((n+1)(1-alpha)) > n per conformal theory.
- Added non-crossing CQR quantile sorting, disjoint signed-x quantile slices, and 10-seed ±1 SD evaluation.
- **V3 (Final Polish, Docs & Integration)**: Re-ran `python3 -m unittest discover -s tests -v` (PASS), synchronized `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and integrated into the repository catalog.
