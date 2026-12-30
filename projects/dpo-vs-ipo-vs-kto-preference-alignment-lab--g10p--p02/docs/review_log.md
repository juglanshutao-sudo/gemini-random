# Review & Remediation Log — P02 (dpo-vs-ipo-vs-kto-preference-alignment-lab--g10p--p02)

- **Batch**: `20261230-g10p`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Removed dead dataset code, switched to scipy.special.expit(-margin), and added beta KL-reward Pareto frontier (0.1..2.0) under 25% noise.
- Isolated bidirectional length confounds (+1.2 and -1.2 at 0% noise) to expose SimPO's discrete length-normalization asymmetry honestly.
- Added +/- 1 SD xerr/yerr error bars and non-overlapping label offsets on Panel 3; visually verified alignment_benchmark.png via view_file.

## Post-Remediation Verification

10 seeds: clean_0pct DPO 92.4% (kl=1.440, gain=1.332), IPO 92.2% (kl=0.130), KTO 90.9%, SimPO 85.3% (len=25.5); noisy_25pct IPO kl=0.039 vs DPO 0.602, KTO 0.949; length_pos (+1.2, 0% noise) SimPO 86.5% (gain=1.152, len=43.2) vs DPO 77.7% (len=49.1); length_neg (-1.2, 0% noise) DPO 77.3% (gain=0.854) vs SimPO 66.8% (gain=0.501, len=17.7), exposing discrete log p / L shortening bias.
