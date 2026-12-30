# Welch 重叠分段功率谱 vs 周期图、Bartlett 与 DPSS 多锥度 PSD 探索实验

- **批次 / 槽位**：`20261231-gem-51w3` / `P12`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **入口文件**：`experiment.py`

## 简介
在 N=1024 三工况 × 12 种子上对比 Welch（50% 重叠 Hann）、Periodogram、Bartlett 与 DPSS Multitaper（NW=4, K=7，经 Parseval 积分核验归一化无误）。官方结论：有条件成立（R1 宽带 AR2 与 R2 红噪声 AR1 下 Welch 对数谱失真 1.19/1.20 dB 显著优于周期图 5.95 dB、Bartlett 1.59/1.70 dB 与多锥度 1.68 dB；R3 近距双音下 Welch 因短窗分辨率受限退化至 25.87 mHz）。

## V3 独立评审修复与复验
独立评审 #2/#3 实测验证单边 PSD 与 DPSS 单位能量窗 Parseval 归一化精确一致，并明确说明 R3 主瓣宽度与栅栏锁 bin 机制。

## 权威参照
- [Welch (1967) — The Use of Fast Fourier Transform for the Estimation of Power Spectra, IEEE Trans. Audio Electroacoust.](https://doi.org/10.1109/TAU.1967.1161901)
- [Thomson (1982) — Spectrum Estimation and Harmonic Analysis (Multitaper), Proc. IEEE](https://doi.org/10.1109/PROC.1982.12433)
- [Percival & Walden (1993) — Spectral Analysis for Physical Applications, Cambridge Univ. Press](https://doi.org/10.1017/CBO9780511622762)
