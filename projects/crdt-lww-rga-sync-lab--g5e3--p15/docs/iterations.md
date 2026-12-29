# Iteration Log — P15 (`crdt-lww-rga-sync-lab--g5e3--p15`)

- **V0 (Topic Claim & Research)**: Claimed `P15` on `lab/coordination` (`20261230-g5e3`), verified zero overlap with all 64 prior projects (Batches 1–4) and `codex-random`, and collected >=3 verified references in `_lab/batches/20261230-g5e3/candidates.md`.
- **V1 (Functional Build & Initial Verification)**: Implemented `src/crdt_lab.py`, automated test suite, and initial benchmark/demo outputs; passed V1 automated tests.
- **V2 (Adversarial Review & Remediation)**: Addressed all HIGH/MEDIUM findings from 1 independent reviewer (Interactive/AI/Systems):
- Implemented the complete LWWSet class (add/remove bias, lookup, and commutative merge) to fulfill the project scope.
- Guarded unknown parent IDs in RGASequence.insert_after before mutating local replica state.
- **V3 (Final Polish, Docs & Integration)**: Re-ran `python3 -m unittest discover -s tests -v` (PASS), synchronized `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and integrated into the repository catalog.
