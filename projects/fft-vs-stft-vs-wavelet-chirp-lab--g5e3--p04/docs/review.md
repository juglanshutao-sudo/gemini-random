# Independent Adversarial Review Record — P04 (`fft-vs-stft-vs-wavelet-chirp-lab--g5e3--p04`)

- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Pass**: Wave-2 Independent Adversarial Audit (post-V1, pre-V2)
- **Final V2/V3 Verification**: `python3 -m unittest discover -s tests -v` -> **PASS** (`visual_verification: verified_via_view_file`)

## Findings Raised & V2 Remediation Applied

- Fixed single-sided FFT DC/Nyquist 2x scaling bug and STFT frame center alignment to (starts+(nperseg-1)/2)/fs.
- Added reflect-padding and Nyquist frequency validation to Morlet-CWT and evaluated all methods on a shared [0.15, 1.85]s interior window.
- Replaced single on-grid burst with 15 off-grid Monte Carlo bursts, added warmed 25-repeat median compute_ms, and converted Panel 3 to dual y-axes (Hz vs ms).

## Residual Environment Limitations

- Remote GitHub push is pending local credentialed push (`completed_local_pending_remote_push`).
- All generated figures/outputs were verified directly in the sandbox.
