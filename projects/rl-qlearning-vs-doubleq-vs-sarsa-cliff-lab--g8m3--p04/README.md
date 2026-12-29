# Tabular RL Control Lab: Q-Learning vs Double-Q vs SARSA vs Expected SARSA

- **批次 / 槽位**: `20261230-g8m3` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats)
- **视觉复验**: `verified_via_view_file`

## 项目简介

20-seed tabular RL benchmark evaluating online safety vs greedy optimality on CliffWalk (slip=0 and slip=0.1) alongside maximization bias on Sutton & Barto Example 6.7.

## 核心机制

Randomized tie-breaking argmax_random across all agents including Double-Q, per-seed smoothed 95% CI, stochastic slip_prob=0.1 CliffWalk, greedy evaluation pass, and post-init peak Q(A,Left) measurement.

## V2–V3 实测结果与验收结论

20 seeds CliffWalk: Q-Learning online0=-49.54, greedy0=-13.0, slip01=-36.70, falls=180.2; Double-Q online0=-41.51, greedy0=-80.8, slip01=-30.39, falls=138.3; SARSA online0=-22.93, greedy0=-33.8, slip01=-32.91, falls=84.2; Expected-SARSA online0=-21.82, greedy0=-15.0, slip01=-32.06, falls=79.0. MaxBias first100_left: Double-Q 14.0% (post_init_peak_Q=-0.002) vs Q-Learning 74.9% (0.093).

## V2 独立对抗评审整改摘要

- Replaced deterministic np.argmax in Double-Q with argmax_random and fixed 3.79x inflated CI by computing SE after per-seed smoothing.
- Added slip_prob=0.1 CliffWalk, greedy_eval_mean, and post-init peak Q(A,Left) over episodes 15..300.
- Raised Panel 2 ylim to (0, 100) with 95% CI shading (visually re-verified via view_file).

## 参考项目与文献

- http://www.gatsby.ucl.ac.uk/~dayan/papers/wd92.html
- https://proceedings.neurips.cc/paper/3964-double-q-learning.pdf
- https://www.microsoft.com/en-us/research/publication/theoretical-empirical-analysis-expected-sarsa/?lang=ko-kr
- https://gymnasium.farama.org/environments/toy_text/cliff_walking/
- https://github.com/Farama-Foundation/Gymnasium/blob/main/gymnasium/envs/toy_text/cliffwalking.py
