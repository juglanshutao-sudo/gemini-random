# 离散小波滤波器组四族基准台 (Haar vs db4 vs sym4 vs coif2 压缩与 BayesShrink 去噪)

- **批次 / 槽位**: `20261231-g37a` / `P02`
- **类别**: `F`（探索研发：`True`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 项目简介
基于 4 级 Mallat 周期正交 DWT 滤波器组，在单线程 BLAS 与 5 随机信号种子下对比 Haar (db1)、Daubechies-4 (db4)、Symlet-4 (sym4) 与 Coiflet-2 (coif2) 的 Top-k 稀疏压缩 PSNR、BayesShrink 去噪 SNR 增益与往返变换延迟。

## 核心机制与 V2 整改亮点
V2 修正函数命名为 bayesshrink_denoise、预计算 QMF 滤波器对消除热路径开销、移除 compress 扫描中的 0.0 伪哨兵、使测试信号随 seed 真实变化、补齐 levels/n/keep_ratio 前置参数校验并消除 Panel D 中 Symlet-4 与 Coiflet-2 标签重叠；实测 Top-10% 保留率下 Symlet-4（37.80±2.94 dB）与 db4（37.73±3.40 dB）领先 Haar（20.80±0.36 dB）+17.0 dB，N=2048 BayesShrink 去噪下 Coiflet-2 达 +10.61±1.24 dB（0.380 ms），db4/sym4 约 +10.45 dB（0.266–0.269 ms）。

## 基准图表
![V2 Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

**差距分析**：主流数值库（NumPy/SciPy）未内置正交小波滤波器组稀疏压缩—去噪—延迟联合帕累托基准；本作品从精确 QMF 系数出发实现零依赖 4 级 Mallat DWT/IDWT 与 BayesShrink 完整对比。

## 独立对抗评审与复验
- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审摘要**：R1 指出 visushrink_denoise 实为 BayesShrink、compress 含 0.0 哨兵、seed 未驱动信号变化及重复计算 QMF；R2 指出缺少 levels/n/keep_ratio 前置校验与零信号 PSNR 除零风险；R3 指出 Panel D 中 Symlet-4 与 Coiflet-2 标签直接重叠。V2 全部修复并重跑基准通过视觉复验。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
