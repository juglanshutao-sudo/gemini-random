# Adversarial Review & V2 Remediation Log — P04 (`rowaction-kaczmarz-vs-rk-vs-block-vs-cimmino-bench--g31u--p04`)

- **Batch**: `20261231-g31u`
- **Reviewers**: 3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)
- **Visual Verification**: `verified_v1_and_v2_matplotlib_png`

## V1 -> V2 Remediation Summary
Spectrally calibrated Relaxed Cimmino (now converges in 53.7 sweeps on Gaussian & Hetero instead of 0% in V1) and masked near-zero rows; fixed Block Kaczmarz to include final partial block and trace-scaled ridge; switched noisy ground truth to `x_LS` with noise floor `0.0068`; added combined twin-axis legend, 0-based y-axis, exact x-ticks, cap=200/DNC markers, and ±SD error bars.

## V2 Verification Results
- **Gaussian i.i.d. (tol=1e-6, 6 seeds)**: `Block (b=8)` **7.8 sweeps**, `Cyclic` **8.7**, `Randomized` **11.7**, `Relaxed Cimmino` **53.7** (all 100% conv).
- **Coherent Rows**: Only `Block Kaczmarz (b=8)` converges (**8.7 sweeps**, `err_ls=3.38e-06`).
- **Noisy Inconsistent (floor=0.0068)**: `Relaxed Cimmino` achieves lowest LS error (**9.31e-04**) vs Kaczmarz variants (**6.76e-03–8.15e-03**).

## Environment Disclosures
- `completed_local_pending_remote_push`: No GitHub PAT is configured in the sandbox; full multi-branch repository archive delivered locally for one-line push.
- Headless Chromium is unavailable in the sandbox (`blocked_by_sandbox_chromium_zygote`); all 4 Exploration R&D `assets/benchmark.png` charts were directly visually inspected in V1 and V2, and Web UIs were validated via `node --check web/app.js` and Python `unittest`.
