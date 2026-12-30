# Review & Remediation Log — P14 (diffusion-ddpm-vs-ddim-2d-schedule-sim--g11q--p14)

- **Batch**: `20261230-g11q`
- **Review Coverage**: 1 independent reviewer (Interactive/AI/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Added strict parameter guards for 1<=n_steps<=T_train, sigma0>0, n_samples>=1, k>=1 in make_gmm_ring, and sigma>0 in rbf_mmd2.
- Expanded unit test suite covering all invalid parameter ValueError paths.

## Post-Remediation Verification

Verified 600-sample 8-mode GMM ring MMD^2: DDIM-cosine (20 steps, eta=0.5) 0.00212, DDPM-linear (T=100) 0.00227, DDPM-cosine (T=100) 0.00305, DDIM-cosine (20 steps, eta=0) 0.00374; all V2 parameter guard tests PASS.
