# Independent Adversarial Review & Remediation — P04 (`bo-gp-ei-vs-tpe-vs-cmaes-blackbox-lab--g7h5--p04`)

- **Reviewer Scope**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Status**: Completed in Wave 2; all blocking and major findings remediated in V2 and re-verified in V3.

## Key Remediation Highlights (V1 -> V2 -> V3)
Removed oracle noise leakage from GP-EI and switched to posterior-mean incumbent; upgraded CMA-ES with full CSA (p_sigma) + rank-1 (p_c) + rank-mu updates; added uniform prior & 256 candidates to TPE; renamed Sobol-LHS to LHS-Random and reported medians/IQRs.

## Post-Remediation Verification
- **Automated Tests**: PASS (`tests_passed: true`)
- **Visual Verification**: `verified_via_view_file`
- **Verified Metrics**: 10 seeds (T=60): Branin-2D median regret GP-EI 0.023, CMA-ES 0.155, LHS 0.331, TPE 1.082; Rosenbrock-4D GP-EI 6.183, CMA-ES 18.491, LHS 38.618, TPE 117.176; Noisy-Ackley-3D (sigma=0.15) GP-EI 0.610, CMA-ES 2.064, LHS 2.989, TPE 4.183.
