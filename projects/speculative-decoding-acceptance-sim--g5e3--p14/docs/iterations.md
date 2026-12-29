# Iteration Log — P14 (`speculative-decoding-acceptance-sim--g5e3--p14`)

- **V0 (Topic Claim & Research)**: Claimed `P14` on `lab/coordination` (`20261230-g5e3`), verified zero overlap with all 64 prior projects (Batches 1–4) and `codex-random`, and collected >=3 verified references in `_lab/batches/20261230-g5e3/candidates.md`.
- **V1 (Functional Build & Initial Verification)**: Implemented `src/speculative_sim.py`, automated test suite, and initial benchmark/demo outputs; passed V1 automated tests.
- **V2 (Adversarial Review & Remediation)**: Addressed all HIGH/MEDIUM findings from 1 independent reviewer (Interactive/AI/Systems):
- Added strict _validate_probs(p, q) checking non-negativity, finite values, matching vocabulary lengths, and unit sum.
- Added closed-form theoretical_speedup(beta, gamma, cost_ratio) and verified empirical match in results/metrics.json.
- **V3 (Final Polish, Docs & Integration)**: Re-ran `python3 -m unittest discover -s tests -v` (PASS), synchronized `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and integrated into the repository catalog.
