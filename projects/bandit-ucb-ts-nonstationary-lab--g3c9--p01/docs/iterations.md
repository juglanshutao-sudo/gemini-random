# V0–V3 Iteration Log — P01 (`bandit-ucb-ts-nonstationary-lab--g3c9--p01`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P01` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/run_benchmark.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples):
- Added `StationaryEnv` control arm to quantify forgetting cost directly.
- Aligned effective horizons to `H_eff = 200` (`gamma = 0.995`, `tau = 200`) and raised `xi = 0.6`.
- Randomized zero-count arm tie-breaking in `SW-UCB`, restricted `post_bp_200` to abrupt-shift environments, switched to exact Student-t 95% CIs, regenerated 3-panel `results/nonstationary_bandits.png` (visually verified via `view_file`).
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
