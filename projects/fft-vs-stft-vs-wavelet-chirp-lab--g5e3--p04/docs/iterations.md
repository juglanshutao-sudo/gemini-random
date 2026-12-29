# Iteration Log — P04 (`fft-vs-stft-vs-wavelet-chirp-lab--g5e3--p04`)

- **V0 (Topic Claim & Research)**: Claimed `P04` on `lab/coordination` (`20261230-g5e3`), verified zero overlap with all 64 prior projects (Batches 1–4) and `codex-random`, and collected >=3 verified references in `_lab/batches/20261230-g5e3/candidates.md`.
- **V1 (Functional Build & Initial Verification)**: Implemented `src/run_benchmark.py`, automated test suite, and initial benchmark/demo outputs; passed V1 automated tests.
- **V2 (Adversarial Review & Remediation)**: Addressed all HIGH/MEDIUM findings from 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples):
- Fixed single-sided FFT DC/Nyquist 2x scaling bug and STFT frame center alignment to (starts+(nperseg-1)/2)/fs.
- Added reflect-padding and Nyquist frequency validation to Morlet-CWT and evaluated all methods on a shared [0.15, 1.85]s interior window.
- Replaced single on-grid burst with 15 off-grid Monte Carlo bursts, added warmed 25-repeat median compute_ms, and converted Panel 3 to dual y-axes (Hz vs ms).
- **V3 (Final Polish, Docs & Integration)**: Re-ran `python3 -m unittest discover -s tests -v` (PASS), synchronized `project.json`, `README.md`, `docs/review.md`, and `docs/iterations.md`, and integrated into the repository catalog.
