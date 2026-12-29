# V0–V3 Iteration Log — P08 (`csv-schema-anomaly-profiler--g3c9--p08`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P08` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/csv_profiler.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 1 independent reviewer (Real-Demand CLI Adversarial Audit):
- Guarded empty, BOM-only, and whitespace-only inputs cleanly without `IndexError`.
- Filtered numeric sentinels (`-999`, `-9999`, `99999`) before IQR/MAD outlier computation.
- Switched to `statistics.quantiles(..., n=4, method='inclusive')`.
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
