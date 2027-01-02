# Low-Rank Adaptation Lab: LoRA vs DoRA vs Random-Basis vs Full Fine-Tuning

- **Batch**: `20261230-g6f4` | **Slot**: `P02` | **Category**: `E`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
Controlled 10-seed adaptation benchmark comparing LoRA, DoRA (magnitude-direction decomposition), Random-Basis projection, and Full Fine-Tuning on low-rank (r=4) vs high-rank (r=24) weight shifts.

## Core Mechanism
Simultaneous (non-in-place) LoRA A/B gradient step, decoupled task vs init RNG seeds, k=true_rank bi-subspace SVD alignment with zero-update guard, positive magnitude clamping (mag>=1e-6), and 10-seed ddof=1 log-MSE + alignment analysis.

## Verified V2/V3 Benchmark & Test Results
10 seeds: low_rank_r4 LoRA-r4 (384p) MSE 0.00001+/-0.00000 (align=0.998), DoRA-r4 (432p) 0.00002+/-0.00000 (align=0.998), Full-FT (2304p) 0.00010 (align=0.998), RandBasis-r8 (384p) 0.00426 (align=0.573); high_rank_r24 Full-FT 0.00010 (align=0.978), DoRA-r8 0.00136+/-0.00011 (align=0.613) vs LoRA-r8 0.00140+/-0.00011 (align=0.333), DoRA-r4 0.00264 (align=0.563) vs LoRA-r4 0.00271 (align=0.166).

## Verified References
- https://arxiv.org/abs/2106.09685
- https://github.com/microsoft/lora
- https://arxiv.org/pdf/2402.09353
- https://github.com/NVlabs/DoRA
- https://github.com/huggingface/peft
