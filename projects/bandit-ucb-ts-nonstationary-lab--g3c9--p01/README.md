# P01 · Non-Stationary Multi-Armed Bandit Lab (UCB1 / D-UCB / SW-UCB / TS / D-TS)

- **Batch**: `20261230-g3c9` | **Category**: `E` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Exploration R&D
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview
Controlled non-stationary bandit benchmark comparing stationary UCB1/TS against discounted and sliding-window variants under stationary control, abrupt shift, and sinusoidal drift.

## Core Mechanism
Matched effective horizon H_eff=200 (gamma=0.995, tau=200), xi=0.6 exploration bonus, Student-t 95% CIs across 20 seeds, and breakpoint-only recovery tracking.

## Key Results & Verification
- **Stationary Control (`T=2400`, 20 seeds)**: Standard TS achieves `23.92 ± 2.52` regret (`97.86%` optimal arm rate), whereas D-TS(0.995) pays a forgetting tax (`130.25 ± 5.63`) and D-UCB/SW-UCB incur `260.24`/`249.05`.
- **Abrupt Shift**: D-TS(0.995) achieves the lowest cumulative regret (`149.26 ± 8.66`, `83.92%` optimal) vs stationary TS (`488.01 ± 41.45`, only `0.06%` post-breakpoint recovery), while D-UCB(0.995) achieves the fastest 200-step post-breakpoint recovery (`81.5%`).
- **Sinusoidal Drift**: UCB1 (`235.45 ± 10.58`) and SW-UCB(200) (`242.16 ± 7.04`) remain competitive; EpsGreedy (`621.76`) and stationary TS (`526.49`) suffer severe lag.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/run_benchmark.py`

## Verified References
- https://github.com/SMPyBandits/SMPyBandits/blob/master/NonStationaryBandits.md
- https://arxiv.org/abs/0805.3415
- https://arxiv.org/abs/1707.09727

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
