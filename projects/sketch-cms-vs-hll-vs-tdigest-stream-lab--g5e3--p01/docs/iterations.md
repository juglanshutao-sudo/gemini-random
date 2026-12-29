# Iteration Log — P01 (`sketch-cms-vs-hll-vs-tdigest-stream-lab--g5e3--p01`)

- **V0 (Topic Claim & Research)**: Claimed `P01` on `lab/coordination` (`20261230-g5e3`), verified zero overlap with all 64 prior projects (Batches 1–4) and `codex-random`, and collected >=3 verified references in `_lab/batches/20261230-g5e3/candidates.md`.
- **V1 (Functional Build & Initial Verification)**: Implemented `src/run_benchmark.py`, automated test suite, and initial benchmark/demo outputs; passed V1 automated tests.
- **V2 (Adversarial Review & Remediation)**: Addressed all HIGH/MEDIUM findings from 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples):
- Budgeted TDigest staging buffer inside the declared memory_kb cap so equal-byte comparison against Reservoir Sampling is strictly fair.
- Added bounded SpaceSaving heap compaction (<=2*capacity) and count==0 no-op guard to prevent unbounded stale heap growth.
- Added min_val/max_val tail interpolation and finite-value guard in TDigest.
- Expanded all three tasks to 5 seeds with mean ± 1 SD reporting, clamped exact-0 log-scale floor (1e-4) in plots, and overlaid theoretical HLL 1.04/sqrt(m) curve.
- **V3 (Final Polish, Docs & Integration)**: Re-ran `python3 -m unittest discover -s tests -v` (PASS), synchronized `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and integrated into the repository catalog.
