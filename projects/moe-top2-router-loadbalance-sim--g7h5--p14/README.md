# Mixture-of-Experts (MoE) Top-K, Expert-Choice & Aux-Loss-Free Router Simulator

- **Batch**: `20261230-g7h5` | **Slot**: `P14` | **Category**: `E`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/moe_router_sim.py`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `not_applicable_cli`

## Summary
MoE routing simulator comparing Top-1, Top-2, Expert-Choice, and DeepSeek-V3 style Auxiliary-Loss-Free sigmoid-bias load balancing under skewed expert popularity.

## Core Mechanism
Seeded tie-breaking jitter + unbiased token arrival shuffling, capped Expert-Choice (cap<=T), and bounded sigmoid-affinity dynamic expert bias updates.

## Verified V2/V3 Benchmark & Test Results
Skewed 8-expert workload: Top-1 drop=61.91% (CV=1.337), Top-2 drop=49.41% (CV=0.966), Expert-Choice load_cv=0.0 (zero-routed=3.91%), Aux-Loss-Free (30 steps) cuts drop_rate to 3.03% (CV=0.2955).

## Verified References
- https://arxiv.org/abs/2101.03961
- https://arxiv.org/abs/2202.09368
- https://arxiv.org/abs/2408.15664
- https://github.com/deepseek-ai/deepseek-v3
- https://github.com/mistralai/megablocks-public
