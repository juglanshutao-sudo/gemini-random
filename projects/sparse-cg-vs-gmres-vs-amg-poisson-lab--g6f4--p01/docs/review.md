# Independent Adversarial Review & Remediation — P01 (`sparse-cg-vs-gmres-vs-amg-poisson-lab--g6f4--p01`)

- **Reviewer Scope**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Status**: Completed in Wave 2; all blocking and major findings remediated in V2 and re-verified in V3.

## Key Remediation Highlights (V1 -> V2 -> V3)
Added Zebra y-line smoother (MG-LineGS); split setup_ms vs solve_ms warmed median timing; fixed GMRES(m) max_matvecs overrun & true residual verification; added Manteuffel shift fallback in IC(0); switched convergence x-axis to work_units with dashed PCG-Jacobi.

## Post-Remediation Verification
- **Automated Tests**: PASS (`tests_passed: true`)
- **Visual Verification**: `verified_via_view_file`
- **Verified Metrics**: 31x31 grid (tol=1e-8): eps_x=1.0 MG-PointGS 7 cyc (46.7 wu, 8.06ms), MG-LineGS 5 cyc (50.0 wu, 33.15ms), PCG-IC0 34 iters (68.0 wu, setup 8.04ms + solve 27.72ms), CG 92 iters (3.76ms), GMRES(20) 204 iters (11.49ms); eps_x=0.05 MG-LineGS 5 cyc vs MG-PointGS 30 cyc; eps_x=0.005 MG-PointGS stalls (45 cyc, res=2.11e-5) while MG-LineGS converges in 3 cyc (30.0 wu, res=1.58e-9, 16.90ms) and PCG-IC0 in 11 iters (22.0 wu).
