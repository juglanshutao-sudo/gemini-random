# Independent Adversarial Review & Remediation — P02 (`lora-vs-dora-vs-full-rank-adaptation-lab--g6f4--p02`)

- **Reviewer Scope**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Status**: Completed in Wave 2; all blocking and major findings remediated in V2 and re-verified in V3.

## Key Remediation Highlights (V1 -> V2 -> V3)
Fixed in-place B mutation corrupting gA in train_lora; added zero-update guard & bi-subspace alignment (k=true_rank); decoupled task/init seeds across 10 seeds (ddof=1); clamped DoRA mag >= 1e-6; upgraded chart to log-scale MSE + dual-axis alignment.

## Post-Remediation Verification
- **Automated Tests**: PASS (`tests_passed: true`)
- **Visual Verification**: `verified_via_view_file`
- **Verified Metrics**: 10 seeds: low_rank_r4 LoRA-r4 (384p) MSE 0.00001+/-0.00000 (align=0.998), DoRA-r4 (432p) 0.00002+/-0.00000 (align=0.998), Full-FT (2304p) 0.00010 (align=0.998), RandBasis-r8 (384p) 0.00426 (align=0.573); high_rank_r24 Full-FT 0.00010 (align=0.978), DoRA-r8 0.00136+/-0.00011 (align=0.613) vs LoRA-r8 0.00140+/-0.00011 (align=0.333), DoRA-r4 0.00264 (align=0.563) vs LoRA-r4 0.00271 (align=0.166).
