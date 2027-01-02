# V0–V3 Iteration Log — P16 (`quic-cubic-bbr-congestion-sim--g6f4--p16`)

- **V0 (Scoping & References)**: Registered slot `P16` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–5.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/cc_sim.py`, automated tests, and initial benchmarks/charts; all V1 tests passed.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Upgraded CUBIC to RFC 9438 (W_cubic + W_est + slow start); upgraded BBR to 10-RTT windowed BtlBw max-filter + periodic ProbeRTT; added bw>0 guard and binomial packet loss. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
