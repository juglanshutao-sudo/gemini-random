# Iteration Log — P12 (`shader-sdf-raymarch-studio--g5e3--p12`)

- **V0 (Topic Claim & Research)**: Claimed `P12` on `lab/coordination` (`20261230-g5e3`), verified zero overlap with all 64 prior projects (Batches 1–4) and `codex-random`, and collected >=3 verified references in `_lab/batches/20261230-g5e3/candidates.md`.
- **V1 (Functional Build & Initial Verification)**: Implemented `index.html`, automated test suite, and initial benchmark/demo outputs; passed V1 automated tests.
- **V2 (Adversarial Review & Remediation)**: Addressed all HIGH/MEDIUM findings from 1 independent reviewer (Interactive/AI/Systems):
- Normalized and validated ray direction rd against zero-length vectors.
- Handled interior ray starts (d < 0) cleanly and added unit tests covering opSubtract and sdBox.
- **V3 (Final Polish, Docs & Integration)**: Re-ran `node tests/test_sdf_engine.js` (PASS), synchronized `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and integrated into the repository catalog.
