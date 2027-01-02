# Independent Adversarial Review — P04 (`adamw-vs-muon-vs-lbfgs-illcond-lab--g4d2--p04`)

- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Verdict After V2 Remediation**: PASS (all unit/regression tests passing)

## Findings & V2 Remediation

- Normalized target matrix `||M||_F = 1.0` across condition numbers so initial loss scale is strictly comparable.
- Added matched cosine LR decay across `SGD+Mom`, `AdamW`, and `Muon(NS-5)`, eliminating Muon's V1 constant-LR oscillation floor.
- Hardened `run_lbfgs` with a finite curvature guard, history reset on non-descent directions, and accepted-iterate logging.
- Reported 3-seed mean relative loss `L(t)/L(0)` in scientific notation alongside evals-to-`1e-4` and wall-clock ms.

## Visual & Environment Verification Notes

- `visual_verification`: `verified_via_view_file`
- Sandbox limitations honestly recorded: no GitHub remote credentials in container (`completed_local_pending_remote_push`); headless Chromium is blocked by container zygote/seccomp for HTML UIs (`P10`–`P13`), while PNG charts (`P01`–`P04`) were visually inspected via `view_file`.
