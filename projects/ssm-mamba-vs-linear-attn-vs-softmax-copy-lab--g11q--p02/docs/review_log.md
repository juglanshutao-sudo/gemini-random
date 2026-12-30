# Review & Remediation Log — P02 (ssm-mamba-vs-linear-attn-vs-softmax-copy-lab--g11q--p02)

- **Batch**: `20261230-g11q`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed BLOCKER oracle leakage by removing is_signal/slot_ids from all models; SelectiveSSM now derives input-dependent Delta(x_t) purely from X_k.
- Vectorized all 4 models fairly, fixed constant 4:1 distractor ratio in capacity scaling, and added temp>0 / 0<decay<=1 / shape guards.
- Added warmup, 10 seeds, 8.3% chance baseline, shared top legend, and clearly distinguishable SoftmaxAttn/SelectiveSSM overlay; visually verified V2 seq_mixing_benchmark.png via view_file.

## Post-Remediation Verification

10 seeds (d=32, Vocab=12, chance=8.3%, zero-oracle gate): L=256 Selective Copying Recall SelectiveSSM 97.8% vs SoftmaxAttn 95.7% vs FixedSSM 14.4% vs LinearAttn 10.1%; K=48 Fixed-State Capacity Saturation (4:1 constant length ratio) SoftmaxAttn 96.8% vs SelectiveSSM 56.1% vs FixedSSM 16.9% vs LinearAttn 9.9%.
