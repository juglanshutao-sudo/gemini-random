# V0–V3 Iteration Log — P16 (`raft-consensus-partition-sim--g3c9--p16`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P16` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/raft_sim.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 1 independent reviewer (Interactive/Systems Audit):
- Fixed Raft §5.3 truncation so mismatched/stale uncommitted peer suffixes are truncated even on empty heartbeats, set exact `match_index = prev_idx + len(entries)`, and enforced monotonic `commit_index`.
- Enforced active leader heartbeat lease (`last_heartbeat`) in PreVote handler and added partition-heal regression tests.
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
