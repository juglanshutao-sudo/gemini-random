# Independent Adversarial Review — P01 (`mcmc-hmc-vs-rwmh-funnel-lab--g4d2--p01`)

- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Verdict After V2 Remediation**: PASS (all unit/regression tests passing)

## Findings & V2 Remediation

- Guarded Metropolis acceptance probability with `math.exp(min(0.0, -dH))` to prevent float overflow on positive energy jumps.
- Removed gradient clipping in `CenteredFunnel` and replaced `abs(y) > 40` with `-inf` log-density to avoid biased Hamiltonian dynamics.
- Fixed dual-averaging off-by-one step-size handoff before the first post-warmup draw.
- Separated `log_prob()` for RWMH and cached accepted HMC gradients so all samplers share a matched 6,000 post-warmup evaluation budget with per-target tuned baselines.
- Upgraded ESS to Geyer's paired initial positive sequence via FFT, guarded equal-length `compute_rhat`, and plotted min-dim ESS ±1 SD, max-dim split R-hat, and divergence rate.

## Visual & Environment Verification Notes

- `visual_verification`: `verified_via_view_file`
- Sandbox limitations honestly recorded: no GitHub remote credentials in container (`completed_local_pending_remote_push`); headless Chromium is blocked by container zygote/seccomp for HTML UIs (`P10`–`P13`), while PNG charts (`P01`–`P04`) were visually inspected via `view_file`.
