# GNN Oversmoothing Simulator: GCN vs GAT vs GraphSAGE

- **批次 / 槽位**: `20261230-g10p` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/gnn_sim.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Depth-scaling Graph Neural Network propagation simulator comparing Dirichlet energy decay and node-classification accuracy across GCN, attention-weighted GAT, and residual-concat GraphSAGE from L=1 to L=16 layers.

## 核心机制

Exact normalized Dirichlet energy tracking across layers, temperature-guarded GAT softmax attention (temp > 0), self_weight in [0,1] validation, and zero-edge NaN-safe energy computation.

## V2–V3 实测结果与验收结论

L=1 -> L=16 on 2-community SBM: GCN Dirichlet energy collapses 0.569 -> 0.017 (acc 0.967 -> 0.867); GAT preserves energy 0.356 (acc 0.950); GraphSAGE maintains acc 0.967 (energy 0.025). All unit & guard tests pass.

## V2 独立对抗评审整改摘要

- Added temp > 0 guard eliminating NaN attention weights, self_weight in [0,1] validation, and zero-edge nan-safe Dirichlet energy.
- Expanded unit test suite to verify invalid temperature, self_weight, and edgeless graph handling.

## 参考项目与文献

- https://arxiv.org/abs/1609.02907
- https://arxiv.org/abs/1710.10903
- https://arxiv.org/abs/1706.02216
- https://arxiv.org/abs/2303.10993
