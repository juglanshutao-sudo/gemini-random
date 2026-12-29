# V0–V3 Iteration Log — P04 (`hnsw-vs-ivf-ann-recall-lab--g3c9--p04`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P04` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/run_benchmark.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples):
- Fixed `ExactBruteForce.search` `k == len(base)` boundary and `IVFFlat.search` `nprobe == nlist` full-scan exactness.
- Charged `L*b` hyperplane dot products in LSH eval accounting, tuned `b=6`, deduplicated `d_ep` in HNSW, and generated dual-panel `results/ann_pareto.png` (visually verified via `view_file`).
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
