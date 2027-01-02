# P15 · Haar 小波软阈值 vs DCT 低通 / 中值滤波 / Savitzky-Golay 非二进阶跃去噪探索实验

- **项目 ID**: `haar-wavelet-vs-dct-median-savgol-step-denoise-lab--gem113k0--p15`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `D` — 探索研发与对照实验
- **入口文件**: `experiment.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `3`
- **探索研发官方结论**: `已否证`

## 项目简介

12 种子对照实验（N=512, df=11, t_crit=2.201）：根据 V2 独立评审消除 V1 二进对齐偏差、改用随机非二进阶跃跳变点后，单移位下采样 Haar 软阈值在全部三类场景均未能夺冠——非二进阶跃+高斯噪声下 RMSE=0.1905 显著劣于 Median-9(0.1654, t=+4.12)，脉冲噪声下严重恶化至 1.6396(vs Median-9 0.1539, t=+47.26)，光滑 Chirp 下 0.3181 显著劣于 DCT-LowPass(0.0995, t=+61.50)。官方结论：已否证。

## 探索实验图表与复现结果

![Benchmark Plot](benchmark_plot.png)

运行 `python3 experiment.py` 可逐字节复现 `results.json`（已通过 `PYTHONHASHSEED=0` 与 `PYTHONHASHSEED=42` 跨进程确定性校验）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A/B/C）指出关键方法学问题：hash(r) 致跨进程漂移、denoise_haar 引用全局 N 而非 len(y)，且评审 B 敏锐指出 V1 阶跃跳变点固定在 64 的倍数（二进网格对齐），人为放大了非平移不变 Haar DWT 的优势。
- **V3**: 消除 hash(r) 漂移、改用 len(y) 并加 2^k 断言，同时按评审 B 意见将阶跃跳变点改为随机非二进位置（jitter∈[-15,15]\{0}）；复跑后原假设在三类场景全线落败，诚实改判官方结论为「已否证」，跨进程复验 100% 一致。

## 权威参照（≥3）

- [Donoho, D. L. (1995) — De-noising by Soft-Thresholding, IEEE Trans. Information Theory](https://doi.org/10.1109/18.382009)
- [Coifman, R. R. & Donoho, D. L. (1995) — Translation-Invariant De-Noising (Cycle Spinning)](https://doi.org/10.1007/978-1-4612-2544-7_9)
- [Savitzky, A. & Golay, M. J. E. (1964) — Smoothing and Differentiation of Data, Analytical Chemistry](https://doi.org/10.1021/ac60214a047)
