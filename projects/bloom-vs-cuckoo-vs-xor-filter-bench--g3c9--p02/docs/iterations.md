# V0–V3 Iteration Log — P02 (`bloom-vs-cuckoo-vs-xor-filter-bench--g3c9--p02`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P02` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/run_benchmark.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples):
- Added `Cuckoo11b(MatchedFPR)` baseline and 5-repeat median negative query latency.
- Implemented rollback-safe eviction trail in `CuckooFilter.insert()`, sticky saturation (`== 15`) guard in `CountingBloomFilter.delete()`, and independent SplitMix64 hash words in `Xor8Filter`.
- Updated `CuckooFilter.theoretical_fpr` to occupancy-aware formula and regenerated `results/filter_pareto.png` (visually verified via `view_file`).
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
