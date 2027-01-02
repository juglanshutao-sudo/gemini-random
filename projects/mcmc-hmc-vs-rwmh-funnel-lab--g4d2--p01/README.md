# MCMC Geometry Lab: RWMH vs HMC (Fixed & Dual-Averaging) on Neal's Funnel

- **Batch / Slot**: `20261230-g4d2` / `P01`
- **Category**: `E` (Exploration R&D)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/run_benchmark.py`
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview

Controlled MCMC geometry benchmark comparing tuned RWMH, tuned fixed-step HMC, and dual-averaging HMC across a correlated banana and centered vs. non-centered 10D Neal's Funnel under a matched 6,000 post-warmup evaluation budget.

## Core Mechanism

Overflow-safe leapfrog integrator with cached accepted gradients, Hoffman & Gelman dual-averaging step-size adaptation, Geyer paired initial positive sequence FFT-ESS, and split R-hat diagnostics across 4 seeds.

## Verified V2 Benchmark Results

| Target | Sampler | Min-Dim ESS / 1k Evals (±SD) | Max-Dim Split R-hat | Accept (%) | Divergences (%) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Correlated Banana | RWMH (tuned) | 34.02 ± 6.67 | 1.0081 | 48.41 | 0.00 |
| Correlated Banana | HMC (tuned) | 39.64 ± 8.09 | 1.0042 | 98.50 | 0.00 |
| Correlated Banana | HMC (DualAvg) | 46.95 ± 26.12 | 1.0016 | 89.29 | 0.42 |
| Centered Funnel (10D) | RWMH (tuned) | 2.53 ± 1.10 | 1.1106 | 40.70 | 0.00 |
| Centered Funnel (10D) | HMC (tuned) | 2.92 ± 1.08 | 1.0721 | 86.33 | 0.92 |
| Centered Funnel (10D) | HMC (DualAvg) | 5.12 ± 3.52 | 1.0538 | 67.12 | 3.25 |
| Non-Centered Funnel (10D) | RWMH (tuned) | 12.41 ± 2.36 | 1.0092 | 28.65 | 0.00 |
| Non-Centered Funnel (10D) | HMC (tuned) | 10.26 ± 3.85 | 1.0303 | 95.83 | 0.00 |
| Non-Centered Funnel (10D) | HMC (DualAvg) | **85.23 ± 17.21** | **1.0003** | 84.00 | **0.00** |

**Key Finding:** Reparameterizing Neal's 10D Funnel from centered to non-centered geometry eliminates HMC divergences (3.25% -> 0.00%), brings max-dim split R-hat from 1.0538 down to 1.0003, and lifts `HMC(DualAvg)` min-dim ESS/1k evals by 16.6x (5.12 -> 85.23).

## V2 Adversarial Review Fixes

- Guarded Metropolis acceptance probability with `math.exp(min(0.0, -dH))` to prevent float overflow on positive energy jumps.
- Removed gradient clipping in `CenteredFunnel` and replaced `abs(y) > 40` with `-inf` log-density to avoid biased Hamiltonian dynamics.
- Fixed dual-averaging off-by-one step-size handoff before the first post-warmup draw.
- Separated `log_prob()` for RWMH and cached accepted HMC gradients so all samplers share a matched 6,000 post-warmup evaluation budget with per-target tuned baselines.
- Upgraded ESS to Geyer's paired initial positive sequence via FFT, guarded equal-length `compute_rhat`, and plotted min-dim ESS ±1 SD, max-dim split R-hat, and divergence rate.

## How to Run & Verify

```bash
python3 src/run_benchmark.py && python3 -m unittest discover -s tests -v
```

## Verified References

- https://arxiv.org/abs/1206.1901
- https://jmlr.org/papers/v15/hoffman14a.html
- https://github.com/pyro-ppl/numpyro
- https://github.com/pymc-devs/pymc
