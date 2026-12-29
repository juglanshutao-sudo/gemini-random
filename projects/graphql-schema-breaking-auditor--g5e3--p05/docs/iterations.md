# Iteration Log — P05 (`graphql-schema-breaking-auditor--g5e3--p05`)

- **V0 (Topic Claim & Research)**: Claimed `P05` on `lab/coordination` (`20261230-g5e3`), verified zero overlap with all 64 prior projects (Batches 1–4) and `codex-random`, and collected >=3 verified references in `_lab/batches/20261230-g5e3/candidates.md`.
- **V1 (Functional Build & Initial Verification)**: Implemented `src/graphql_auditor.py`, automated test suite, and initial benchmark/demo outputs; passed V1 automated tests.
- **V2 (Adversarial Review & Remediation)**: Addressed all HIGH/MEDIUM findings from 1 independent reviewer (Real-Demand CLI):
- Implemented single-pass """ block-string and # comment lexer so hashes inside descriptions do not corrupt SDL parsing.
- Added extend type/enum/union merging and union/scalar diffing.
- Upgraded type comparison to recursive AST so covariant output tightening ([String]! -> [String!]!) is not falsely flagged as breaking.
- **V3 (Final Polish, Docs & Integration)**: Re-ran `python3 -m unittest discover -s tests -v` (PASS), synchronized `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and integrated into the repository catalog.
