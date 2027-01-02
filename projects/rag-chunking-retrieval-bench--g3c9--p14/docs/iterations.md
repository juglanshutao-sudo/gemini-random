# V0–V3 Iteration Log — P14 (`rag-chunking-retrieval-bench--g3c9--p14`)

- **V0 (Research & Slot Claim)**: Verified ≥3 open-source/paper references and registered slot `P14` on `lab/coordination` with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), and Batch 2 (`20261230-g2b7`).
- **V1 (Working Prototype & Initial Verification)**: Implemented `src/rag_bench.py` and initial test suite; passed all V1 tests and committed on `batch/20261230-g3c9`.
- **V2 (Independent Review Remediation)**: Addressed all findings raised by 1 independent reviewer (Interactive/Systems Audit):
- Filtered `score <= 0` in `rrf_fuse()` so OOV queries return `[]`.
- Preserved `=`, `@`, `.` inside technical identifier tokens.
- Implemented genuine truncated LSA (`dim=6`) dense retriever and re-ran `results/metrics.json`.
- **V3 (Documentation & Packaging)**: Re-verified full regression suite (`PASS`), generated `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and prepared `--no-ff` merge into `main`.
