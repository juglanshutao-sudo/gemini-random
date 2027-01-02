# Review & Remediation Log — P02 (rope-vs-alibi-vs-yarn-length-extrapolation-lab--g9k4--p02)

- **Batch**: `20261230-g9k4`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed 2 BLOCKERS: removed all artificial ood_mask/pe_scale hacks and eliminated negative target-index wraparound at L=64.
- Removed double 1/sqrt(d) scaling, implemented 4-head geometric ALiBi, and switched to 15 seeds (ddof=1) with target NLL and normalized entropy H/ln(L).
- Re-plotted with log2 x-axis and non-overlapping legends (visually verified via view_file).

## Post-Remediation Verification

15 seeds (ddof=1): L=64 Sinusoidal 97.3% (NLL 0.70), ALiBi 97.1% (0.69), RoPE 50.6% (2.31), YaRN-NTK 50.6% (2.31); L=512 (8x) ALiBi 95.4% (NLL 0.93, normH 0.491), Sinusoidal 95.0% (1.90, 0.757), YaRN-NTK 67.7% (2.51, 0.750) vs RoPE 24.0% (4.48, 0.911).
