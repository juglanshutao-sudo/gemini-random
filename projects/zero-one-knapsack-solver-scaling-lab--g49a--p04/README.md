# 0/1 Knapsack 4-Solver Scaling Lab

- **Batch / Slot**: `20270101-g49a` / `P04`
- **Category**: `F` | **Exploration**: `True` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Pure-Python empirical scaling lab comparing 1D Bottom-Up DP, Iterative Memoized DP, Exact-Rational Branch-and-Bound, and Meet-in-the-Middle across small-capacity (W=200), large-capacity (W=50,000), and strongly correlated (v=w+10) regimes.

## Reference Projects & Gap Analysis
- [Google OR-Tools KnapsackSolver](https://developers.google.com/optimization/pack/knapsack) — **Gap**: Compiled C++ production solver without a pure-Python empirical comparison of DP vs. Meet-in-the-Middle vs. Branch-and-Bound across capacity and correlation regimes.
- [Pisinger's Combo / Minknap](https://hjemmesider.diku.dk/~pisinger/codes.html) — **Gap**: Specialized C research code rather than an accessible pure-Python benchmark demonstrating exact-rational upper bounds and strongly correlated B&B blowup.
- [PuLP / CBC Integer Programming](https://github.com/coin-or/pulp) — **Gap**: General MILP modeling layer with solver overhead rather than direct algorithmic scaling telemetry for exact 0/1 knapsack methods.

## V2 Verified Highlights & Remediation
- Small capacity (n=28, W=200): Branch-and-Bound (0.0590 ms) and 1D DP (0.1981 ms) lead Iterative Memo DP (4.2964 ms) and Meet-in-the-Middle (17.5835 ms).
- Large capacity (n=28, W=50,000): Branch-and-Bound (0.0440 ms [0.0383, 0.0541]) and Meet-in-the-Middle (4.5331 ms) crush pseudo-polynomial 1D DP (61.3936 ms) and Iterative Memo DP (370.4948 ms).
- Strongly correlated (n=28, v=w+10): 1D DP (0.5876 ms [0.5646, 0.5939]) beats Iterative Memo DP (5.5279 ms) and Meet-in-the-Middle (11.9880 ms); B&B capped at n=20 (0.0707 ms [0.0613, 0.2331]) due to exponential blowup.
- R1/R2/R3 V2 fixes: replaced float upper_bound in Branch-and-Bound with exact integer cross-multiplication (fixing silent suboptimal pruning on >2^53 ints and 10^400 OverflowError), converted memo_dp_knapsack to iterative stack (fixing RecursionError at n>=1000), and added explicit (<=20 on corr) legend label + in-panel truncation callout.

## Benchmark Visualization
![Benchmark Scaling](assets/benchmark.png)

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/benchmark.py
```

## Review & Verification
- **Adversarial Review**: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
