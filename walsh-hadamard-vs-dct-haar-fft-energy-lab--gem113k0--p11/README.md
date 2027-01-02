# P11 · 快速沃尔什-阿达玛变换 (FWHT) vs DCT-II / Haar-DWT / 等自由度 rFFT 能量紧致性探索实验

- **项目 ID**: `walsh-hadamard-vs-dct-haar-fft-energy-lab--gem113k0--p11`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `D` — 探索研发与对照实验
- **入口文件**: `experiment.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `3`
- **探索研发官方结论**: `有条件成立`

## 项目简介

12 种子对照实验（N=512, Top-10% 即 51 实自由度, df=11, t_crit=2.201）：在二进 Walsh 阶跃信号上 FWHT 重构 RMSE=0.152 显著优于 rFFT(0.309, t=-13.44)、DCT-II(0.362, t=-10.10) 与 Haar-DWT(0.739, t=-29.35)；但在随机电报信号上显著劣于 Haar-DWT(0.097, t=+14.81)，在光滑 AR(1)+正弦信号上显著劣于 DCT-II(0.078, t=+20.05) 与 rFFT(0.086, t=+17.24)。官方结论：有条件成立。

## 探索实验图表与复现结果

![Benchmark Plot](benchmark_plot.png)

运行 `python3 experiment.py` 可逐字节复现 `results.json`（已通过 `PYTHONHASHSEED=0` 与 `PYTHONHASHSEED=42` 跨进程确定性校验）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A/B/C）指出：使用内置 hash(r) 导致跨进程 PYTHONHASHSEED 复现漂移、复数 FFT 保留 51 复系数与实变换自由度不对等、fwht_ortho 缺少 2^k 长度检查。
- **V3**: 改用确定性索引偏移 seed+r_idx*1000、补齐 2^k 长度断言并将 FFT 改为严格等实自由度（51 Real DOFs）rFFT；PYTHONHASHSEED=0 vs 42 逐字节一致，图表视觉检查通过，结论维持「有条件成立」。

## 权威参照（≥3）

- [Beauchamp, K. G. (1984) — Applications of Walsh and Related Functions](https://www.sciencedirect.com/book/9780120841806/applications-of-walsh-and-related-functions)
- [Ahmed, N., Natarajan, T. & Rao, K. R. (1974) — Discrete Cosine Transform, IEEE Trans. Computers](https://doi.org/10.1109/T-C.1974.223784)
- [Mallat, S. (2008) — A Wavelet Tour of Signal Processing](https://www.sciencedirect.com/book/9780123743701/a-wavelet-tour-of-signal-processing)
