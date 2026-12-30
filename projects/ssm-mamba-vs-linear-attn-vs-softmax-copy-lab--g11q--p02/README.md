# Sequence Mixing Lab: Selective SSM (Mamba-style) vs Fixed SSM vs Linear Attention vs Softmax Attention

- **批次 / 槽位**: `20261230-g11q` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

10-seed zero-oracle selective copying and fixed-state capacity benchmark comparing Softmax Attention, Linear Attention, Fixed-Decay SSM, and Input-Dependent Selective SSM.

## 核心机制

Eliminated oracle signal/slot leakage (all 4 models consume identical (X_k, X_v) embeddings with orthogonal signal-gate direction u_sig + noise; SelectiveSSM computes Delta(x_t) strictly from X_k), vectorized all 4 models fairly, held 4:1 distractor ratio constant across capacity K, and plotted chance baseline (8.3%) + shared top legend.

## V2–V3 实测结果与验收结论

10 seeds (d=32, Vocab=12, chance=8.3%, zero-oracle gate): L=256 Selective Copying Recall SelectiveSSM 97.8% vs SoftmaxAttn 95.7% vs FixedSSM 14.4% vs LinearAttn 10.1%; K=48 Fixed-State Capacity Saturation (4:1 constant length ratio) SoftmaxAttn 96.8% vs SelectiveSSM 56.1% vs FixedSSM 16.9% vs LinearAttn 9.9%.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER oracle leakage by removing is_signal/slot_ids from all models; SelectiveSSM now derives input-dependent Delta(x_t) purely from X_k.
- Vectorized all 4 models fairly, fixed constant 4:1 distractor ratio in capacity scaling, and added temp>0 / 0<decay<=1 / shape guards.
- Added warmup, 10 seeds, 8.3% chance baseline, shared top legend, and clearly distinguishable SoftmaxAttn/SelectiveSSM overlay; visually verified V2 seq_mixing_benchmark.png via view_file.

## 参考项目与文献

- https://arxiv.org/abs/2312.00752
- https://arxiv.org/abs/2006.16236
- https://arxiv.org/abs/2206.11893
- https://github.com/state-spaces/mamba
- https://arxiv.org/abs/2312.04927
