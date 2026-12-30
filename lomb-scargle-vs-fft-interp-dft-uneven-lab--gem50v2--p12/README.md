# Lomb-Scargle 周期图 vs 线性/PCHIP 插值 FFT 与 NU-DFT 非均匀采样探索实验

- **批次 / 槽位**：`20261231-gem-50v2` / `P12`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`已否证`
- **入口文件**：`experiment.py`

## 简介
在等分辨率频率网格（1.90 mHz vs 1.94 mHz）与 3 种采样工况 × 12 种子上对比 Lomb-Scargle、Linear-FFT、PCHIP-Cubic-FFT 与 NU-DFT 峰值频率恢复误差。官方结论：已否证（Lomb-Scargle 在 R1/R2 显著优于 NU-DFT，t=-2.621/-2.356，但未显著优于 Linear-FFT 或 PCHIP-Cubic-FFT，t=-1.496/+0.356）。

## V3 独立评审修复与复验
响应三位独立评审的 [HIGH] 缺陷：将 LS/NU-DFT 网格加密至 5000 点消除 2.45× 分辨率偏差、以 PCHIP 保形三次插值与最小间隔 5ms 替代病态 not-a-knot 样条并重跑 12 种子，诚实维持已否证结论。

## 权威参照
- [Scargle (1982) — Studies in Astronomical Time Series Analysis. II, ApJ 263:835-853](https://doi.org/10.1086/160554)
- [VanderPlas (2018) — Understanding the Lomb-Scargle Periodogram, ApJS 236:16](https://doi.org/10.3847/1538-4365/aab766)
- [Fritsch & Carlson (1980) — Monotone Piecewise Cubic Interpolation (PCHIP), SIAM J. Numer. Anal.](https://doi.org/10.1137/0717021)
