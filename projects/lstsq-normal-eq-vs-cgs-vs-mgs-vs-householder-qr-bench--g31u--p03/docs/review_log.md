# Adversarial Review & V2 Remediation Log — P03 (`lstsq-normal-eq-vs-cgs-vs-mgs-vs-householder-qr-bench--g31u--p03`)

- **Batch**: `20261231-g31u`
- **Reviewers**: 3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)
- **Visual Verification**: `verified_v1_and_v2_matplotlib_png`

## V1 -> V2 Remediation Summary
Removed silent SVD fallback in Normal Eq (honest NaN + `Chol FAIL` annotation); added Björck Augmented MGS (`[A|b]`) alongside Unaugmented MGS (`Qᵀb`); matched `r=1e-4` residual across regimes and κ-sweep; fixed scale-relative thresholds for `1e-16` matrices and `m<n` guard; added measured κ labels, ±SD bands, ε_mach line, and O(κε)/O(κ²εr) reference slopes.

## V2 Verification Results
- **Läuchli (m=11, κ=3.16e+07)**: `MGS (Aug [A|b])` **3.13e-13** & `Householder QR` **4.27e-13** (`orth_err=1.95e-15`) vs `MGS (Qᵀb)` **1.75e-02** and `Normal Eq` **2.92e-02**.
- **Hilbert Tall (κ=4.76e+10)**: `Normal Eq (Chol)` **FAIL (`chol_ok=0.00`)**, `CGS` **1.22e+02**, `MGS (Qᵀb)` **4.47e+03**, while `MGS (Aug [A|b])` **8.35e-02** tracks `Householder QR` **6.08e-02** (`orth_err=2.33e-15`).

## Environment Disclosures
- `completed_local_pending_remote_push`: No GitHub PAT is configured in the sandbox; full multi-branch repository archive delivered locally for one-line push.
- Headless Chromium is unavailable in the sandbox (`blocked_by_sandbox_chromium_zygote`); all 4 Exploration R&D `assets/benchmark.png` charts were directly visually inspected in V1 and V2, and Web UIs were validated via `node --check web/app.js` and Python `unittest`.
