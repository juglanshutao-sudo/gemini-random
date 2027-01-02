# V0–V3 Iteration Log — P05 (`ssh-sshd-config-hardening-auditor--g7h5--p05`)

- **V0 (Scoping & References)**: Registered slot `P05` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/ssh_audit.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Fixed negated '-alg' false positives; switched to quote-aware shlex parsing; wired first-match-wins global deduplication with SSH011 shadow warnings; rejected MaxAuthTries < 1. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
