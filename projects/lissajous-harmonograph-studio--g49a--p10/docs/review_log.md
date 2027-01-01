# Review Log — P10 Lissajous & Damped 4-Pendulum Harmonograph Studio

## Independent Adversarial Review (R5 — Studios & Systems Engines QA)
- [P2] Engine accepted `bool` values (`True`/`False`) as numeric parameters and did not reject `NaN`/`Inf` floats or negative damping coefficients.

## V2 Remediation & Verification
- Added strict `_validate_finite_number` and `_validate_int` guards rejecting `bool`, `NaN`, `Inf`, negative damping, and invalid sample counts.
- Added regression tests covering `bool` and non-finite inputs; verified `unittest` and `node --check web/app.js`.
