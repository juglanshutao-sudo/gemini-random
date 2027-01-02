# V0–V3 Iteration Log — P15 (`software-rasterizer-zbuf-cpu--g3c9--p15`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P15` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/rasterizer.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 1 independent reviewer (Interactive/Systems Audit):
- Added collinear `up`/`view` detection in `look_at()` with an automatic orthogonal fallback axis (NaN-free).
- Exposed explicit `cull_backfaces` parameter and added regression tests.
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
