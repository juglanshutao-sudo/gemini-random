# Preference Alignment Lab: DPO vs IPO vs KTO vs SimPO under Noise & Length Confounding

- **批次 / 槽位**: `20261230-g10p` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

10-seed preference optimization benchmark comparing DPO, IPO, KTO, and SimPO across clean preferences, 25% label-flip noise (including beta KL-reward Pareto frontier), and isolated positive/negative length confounding.

## 核心机制

Numerically stable scipy.special.expit(-margin) gradients, explicit beta sweep (0.1..2.0) Pareto frontier under 25% noise, bidirectional (+1.2 and -1.2) isolated 0%-noise length confounds, and 10-seed mean +/- 1 SD error bars.

## V2–V3 实测结果与验收结论

10 seeds: clean_0pct DPO 92.4% (kl=1.440, gain=1.332), IPO 92.2% (kl=0.130), KTO 90.9%, SimPO 85.3% (len=25.5); noisy_25pct IPO kl=0.039 vs DPO 0.602, KTO 0.949; length_pos (+1.2, 0% noise) SimPO 86.5% (gain=1.152, len=43.2) vs DPO 77.7% (len=49.1); length_neg (-1.2, 0% noise) DPO 77.3% (gain=0.854) vs SimPO 66.8% (gain=0.501, len=17.7), exposing discrete log p / L shortening bias.

## V2 独立对抗评审整改摘要

- Removed dead dataset code, switched to scipy.special.expit(-margin), and added beta KL-reward Pareto frontier (0.1..2.0) under 25% noise.
- Isolated bidirectional length confounds (+1.2 and -1.2 at 0% noise) to expose SimPO's discrete length-normalization asymmetry honestly.
- Added +/- 1 SD xerr/yerr error bars and non-overlapping label offsets on Panel 3; visually verified alignment_benchmark.png via view_file.

## 参考项目与文献

- https://arxiv.org/abs/2305.18290
- https://arxiv.org/abs/2310.12036
- https://arxiv.org/abs/2402.01306
- https://arxiv.org/abs/2405.14734
- https://github.com/princeton-nlp/SimPO
