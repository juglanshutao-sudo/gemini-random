# Review & Remediation Log — P01 (ode-stiff-rk45-vs-bdf-vs-radau-robertson-lab--g9k4--p01)

- **Batch**: `20261230-g9k4`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed Van der Pol RHS equation to standard mu*(1-y1^2)*y2 - y1 and added VdP Radau 1e-12 reference error.
- Added BDF (FD-J) arm for fair analytic-vs-FD Jacobian comparison with warmed repeats=7 median+IQR timing.
- Added t_span validation and finite-difference Jacobian verification unit tests; re-verified 5-arm PNG visually via view_file.

## Post-Remediation Verification

Robertson (rtol=1e-5, repeats=7): RK45 nfev=243260 err=2.40e-5 t=1066.76ms; DOP853 nfev=215042 err=4.80e-4 t=857.38ms; BDF (analytic-J) nfev=320 err=6.07e-5 t=6.86ms; BDF (FD-J) nfev=320 err=6.07e-5 t=7.04ms; Radau (analytic-J) nfev=377 err=2.55e-6 t=4.33ms (246x faster & 9.4x more accurate than RK45). Van der Pol (mu=250): RK45 nfev=507776 err=2.63e-5 t=1939.80ms; BDF (analytic-J) nfev=2221 err=1.39e-2 t=35.27ms; Radau (analytic-J) nfev=3945 err=4.63e-6 t=36.45ms (53x faster).
