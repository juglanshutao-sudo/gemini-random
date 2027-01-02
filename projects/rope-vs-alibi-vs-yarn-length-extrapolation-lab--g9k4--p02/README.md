# Length Extrapolation Positional Encoding Lab: Sinusoidal vs RoPE vs ALiBi vs YaRN-NTK

- **批次 / 槽位**: `20261230-g9k4` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

15-seed associative-recall length-extrapolation benchmark comparing unmodified Sinusoidal, RoPE, 4-head geometric ALiBi, and YaRN-NTK across 1x–8x context lengths (L=64 to 512).

## 核心机制

Pure unmodified positional encoding formulations (zero artificial OOD masks), single 1/sqrt(d) attention scaling, 4-head geometric ALiBi slopes, target NLL and normalized entropy H/ln(L) tracking, and 15-seed ddof=1 confidence intervals.

## V2–V3 实测结果与验收结论

15 seeds (ddof=1): L=64 Sinusoidal 97.3% (NLL 0.70), ALiBi 97.1% (0.69), RoPE 50.6% (2.31), YaRN-NTK 50.6% (2.31); L=512 (8x) ALiBi 95.4% (NLL 0.93, normH 0.491), Sinusoidal 95.0% (1.90, 0.757), YaRN-NTK 67.7% (2.51, 0.750) vs RoPE 24.0% (4.48, 0.911).

## V2 独立对抗评审整改摘要

- Fixed 2 BLOCKERS: removed all artificial ood_mask/pe_scale hacks and eliminated negative target-index wraparound at L=64.
- Removed double 1/sqrt(d) scaling, implemented 4-head geometric ALiBi, and switched to 15 seeds (ddof=1) with target NLL and normalized entropy H/ln(L).
- Re-plotted with log2 x-axis and non-overlapping legends (visually verified via view_file).

## 参考项目与文献

- https://arxiv.org/abs/1706.03762
- https://arxiv.org/abs/2104.09864
- https://arxiv.org/abs/2108.12409
- https://arxiv.org/abs/2306.15595
- https://arxiv.org/abs/2309.00071
