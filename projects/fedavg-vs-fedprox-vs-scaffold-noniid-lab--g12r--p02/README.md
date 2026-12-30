# Federated Learning Non-IID Client-Drift Lab: FedAvg vs FedProx vs SCAFFOLD

- **批次 / 槽位**: `20261230-g12r` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

8-seed Federated Learning client-drift laboratory comparing Centralized SGD, SCAFFOLD (Option II control variates), FedProx (tuned mu=0.05), and FedAvg under 40% partial client participation, stochastic minibatch local SGD, and severe Dirichlet label heterogeneity (alpha=0.05).

## 核心机制

Partial-participation SCAFFOLD global control-variate invariant c_g = sum_k (n_k/N_total) c_k, fixed total gradient-step budget (Rounds x E = 360) isolating drift from under-training, communication float payload accounting (2x for SCAFFOLD), disjoint Dirichlet shards, and dedicated Client Drift ||W_k - W_global||_2 plot.

## V2–V3 实测结果与验收结论

8 seeds (10 clients, 40% participation, minibatch SGD, chance=20%): at alpha=0.05 (40 rounds, E=12) Centralized=79.8%, SCAFFOLD=79.7%, FedProx(mu=0.05)=77.7%, FedAvg=77.6%; under fixed total budget (Rounds x E = 360) at E=36 FedAvg collapses to 65.6% while SCAFFOLD maintains 79.0% with markedly lower parameter drift ||W_k - W_global||_2.

## V2 独立对抗评审整改摘要

- Eliminated degenerate full-participation convex regime by introducing 40% partial client participation, minibatch SGD, harder noisy quadratic-interaction features, and tuned FedProx mu=0.05.
- Fixed SCAFFOLD partial-participation control-variate weighting (n_k/N_total), disjoint Dirichlet shard reassignment, fixed total step budget in E-sweep, and 2x communication payload tracking.
- Upgraded to 2x2 figure with data-driven zoomed y-axes, reversed log alpha-axis, and dedicated Client Drift panel; visually verified V2 fl_benchmark.png via view_file.

## 参考项目与文献

- https://proceedings.mlr.press/v54/mcmahan17a.html
- https://arxiv.org/abs/1812.06127
- https://proceedings.mlr.press/v119/karimireddy20a.html
- https://github.com/flwrlabs/flower
- https://github.com/FedML-AI/FedML
