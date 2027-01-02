# Independent Adversarial Review — P03 (`rk4-vs-verlet-symplectic-kepler-lab--g3c9--p03`)

- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Audit Scope**: Implementation correctness, baseline fairness, edge-case counterexamples, and regression coverage.

## Key Findings (Wave 2 Audit)
1. **Fairness Reviewer**: Noted symplectic integrators conserve energy/angular momentum while introducing secular periapsis phase precession, which needed explicit visualization alongside energy.
2. **Math/Code Reviewer**: Caught hardcoded `T = 2*pi` assuming `mu=1`, missing explicit `escaped` (`E >= 0`) state flag, and `atan2` wrap discontinuity in periapsis precession.
3. **Stats/Counterexamples Reviewer**: Recommended an automated 10-orbit vs 100-orbit secular drift regression test proving RK4 drift scales linearly while Yoshida4 stays bounded.

## V2 Remediation Applied
- Generalized orbital period to `T = 2*pi*sqrt(a^3/mu)` and added explicit `escaped` flag (`E >= 0`).
- Replaced wrapped angle difference with continuous unwrapped signed periapsis precession (`d_theta`).
- Added 3-panel `results/kepler_symplectic.png` showing energy, angular momentum, and precession trade-off (visually verified via `view_file`) plus 10-vs-100 orbit secular drift test.

## Post-Fix Verification
- Automated test suite (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual check status: `verified_via_view_file`
