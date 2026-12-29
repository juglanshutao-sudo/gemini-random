# V0–V3 Iteration Log — P03 (`rk4-vs-verlet-symplectic-kepler-lab--g3c9--p03`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P03` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/run_benchmark.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples):
- Generalized orbital period to `T = 2*pi*sqrt(a^3/mu)` and added explicit `escaped` flag (`E >= 0`).
- Replaced wrapped angle difference with continuous unwrapped signed periapsis precession (`d_theta`).
- Added 3-panel `results/kepler_symplectic.png` showing energy, angular momentum, and precession trade-off (visually verified via `view_file`) plus 10-vs-100 orbit secular drift test.
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
