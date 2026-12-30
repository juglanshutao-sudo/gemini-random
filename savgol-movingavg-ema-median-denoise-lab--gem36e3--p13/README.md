# 高斯与脉冲噪声下一维信号去噪（MovingAvg/EMA/Median/SavGol）实验室

- **项目编号**: `savgol-movingavg-ema-median-denoise-lab--gem36e3--p13`（批次 `20261231-gem-36e3` / 槽位 `P13`）
- **分类**: D — 探索研发与对照基准实验室
- **入口文件**: `experiment.py`
- **独立评审数**: 3
- **官方结论**: **部分成立**

## 概述

12 种子配对实验揭示机制反转：高斯噪声下 MovingAvg（0.0948）显著优于三阶 SavGol（0.1262, t=+20.221），6% 脉冲噪声下 Median（0.1318）碾压 SavGol（0.5166, t=+28.989）。官方结论：部分成立。

## V3 修订与复验

3 名独立评审核验方差增益与因果/零相位差异并确认无数据泄漏；V3 修复图表误差棒标签重叠并复检图像。

## 权威参照

- [Savitzky, A. & Golay, M. J. E. (1964) — Analytical Chemistry](https://pubs.acs.org/doi/10.1021/ac60214a047)
- [SciPy Signal Docs — savgol_filter](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.savgol_filter.html)
- [Wikipedia — Median filter](https://en.wikipedia.org/wiki/Median_filter)
