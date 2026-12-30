# MUSIC 超分辨波达方向估计 vs Capon-MVDR、Bartlett 与空间 FFT 阵列探索实验

- **批次 / 槽位**：`20261231-gem-50v2` / `P13`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **入口文件**：`experiment.py`

## 简介
在 8 阵元半波长 ULA 三工况 × 12 种子上对比 MUSIC、Capon-MVDR、Bartlett 与统一矩形窗 [-60°,60°] 空间 FFT。官方结论：有条件成立（R1 近距非相干双源 MUSIC 0.044° 显著优于 Capon 0.082° 及 Bartlett/Spatial-FFT 16.51°；R2 完全相干多径下 MUSIC 因协方差秩亏退化至 20.77°）。

## V3 独立评审修复与复验
响应评审 [MED] 意见：统一 Spatial-FFT 搜索范围至 [-60°,60°]、移除非对称 Hann 窗并向量化快拍 FFT，验证 Bartlett 与 Spatial-FFT 结果一致（16.514° vs 16.510°）。

## 权威参照
- [Schmidt (1986) — Multiple Emitter Location and Signal Parameter Estimation (MUSIC), IEEE TAP](https://doi.org/10.1109/TAP.1986.1143830)
- [Capon (1969) — High-resolution frequency-wavenumber spectrum analysis, Proc. IEEE](https://doi.org/10.1109/PROC.1969.7278)
- [Van Trees — Optimum Array Processing (Part IV of Detection, Estimation, and Modulation Theory)](https://doi.org/10.1002/0471221104)
