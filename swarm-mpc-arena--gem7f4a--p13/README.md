# Swarm MPC Arena (`P13`)

- **Project ID**: `swarm-mpc-arena--gem7f4a--p13`
- **Batch**: `20261230-gem-7f4a` | **Category**: `F` (工程、科研与算法) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `swarm_mpc_arena.py`

## Overview
Exploratory multi-robot collision avoidance benchmark comparing APF, RVO-lite, and Short-Horizon Sampling-MPC across 3 geometries x 2 noise levels x 5 seeds with per-robot completion metrics, matplotlib plots, and interactive HTML5 live simulator.

## Exploratory Verdict
- **Official Verdict**: `仅部分获得支持`
- **Independent Reviewers**: 3 (Problem & Literature / Method & Implementation / Reproduction & Counterexamples)

## References (>= 3)
- **Reciprocal Velocity Obstacles / ORCA (van den Berg et al.)** (https://gamma.cs.unc.edu/ORCA/): Controlled noise robustness comparison vs APF and Sampling-MPC
- **Artificial Potential Fields (Khatib, 1986)** (https://journals.sagepub.com/doi/10.1177/027836498600500106): Quantified doorway local-minimum failure vs sampling controllers
- **Model Predictive Path Integral / Sampling MPC (Williams et al.)** (https://arxiv.org/abs/1509.01149): Added chance-constrained noise inflation & interactive browser replay

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Addressed all 3 independent reviewers: fixed critical RVO-lite c<=0 flat-penalty bug (replaced with closing-rate penalty), restored fair baselines (true ego state, per-observer sensor noise, shared right-hand tie-breaker, full-horizon wall checks for RVO-lite), added per-robot completion rate. V2 verdict: 仅部分获得支持 (Sampling-MPC maintains highest safety clearance under noise—0.515m vs 0.270m—but fixed RVO-lite achieves higher corridor completion 0.775-0.825 at 5x lower compute, and all local controllers still need turn-taking arbitration in narrow doorways).
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
