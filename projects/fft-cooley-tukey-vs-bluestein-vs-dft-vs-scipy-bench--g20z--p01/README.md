# 离散傅里叶变换算法精度与扩展基准台 (Cooley-Tukey vs Bluestein vs Naive DFT vs SciPy PocketFFT)

- **槽位 / 批次**: `P01` / `20261230-g20z`
- **分类**: `F` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在 2 的幂长度 N∈[64, 8192] 与素数长度 N∈[67, 4099] 单线程基准（reps=7）下，定量对比迭代基-2 Cooley-Tukey FFT、Bluestein Chirp-Z 任意长度 FFT、朴素 O(N²) DFT 与 SciPy PocketFFT 的墙钟扩展斜率 α（精确 Student-t 95% CI）、相对 L2 误差与 Parseval 能量守恒误差。

## 核心机制

在 Bluestein Chirp-Z 与朴素 DFT 中引入整数模相约简（(k²) mod 2N 与 (k·m) mod N），消除大 N 下浮点相位缠绕损失，使素数 N=4099 下 Bluestein 相对 L2 误差稳定在 1.05×10⁻¹⁵ 机器精度级。

## V2–V3 实测结果与验收结论

单线程实测（reps=7）：2 的幂 N=2048 时 Naive DFT 耗时 228.18 ms（α=2.25±0.12），而 Cooley-Tukey 仅 0.184 ms（1,241× 加速；N=8192 仅 0.565 ms，α=0.52±0.11）、Bluestein 0.998 ms（N=8192 为 3.905 ms，α=0.64±0.13）、SciPy PocketFFT 0.018 ms（N=8192 为 0.051 ms）；素数长度 N=2053 时 Bluestein（1.824 ms，N=4099 为 3.733 ms，α=0.70±0.12）较 Naive DFT（212.03 ms，α=2.14±0.30）加速 116×。经模相约简后，全部实现在 N≤8192 与素数 N≤4099 上相对 L2 误差均在 2.89×10⁻¹⁶–1.05×10⁻¹⁵ 之间，Parseval 误差 ≤ 4.09×10⁻¹⁶。

## V2 独立对抗评审整改摘要

- 在 Bluestein 与 Naive DFT 中引入整数模相约简 ((k*k) % (2*n) 与 (k*m) % n)，消除大 N 浮点相位精度损失。
- 补齐严格 1D 输入校验、零能量信号 Parseval 防护、精确 scipy.stats.t 95% CI，并将规模扩展至 N=8192（朴素 DFT 限至 2048）且记录 IQR 带。
- 将 Panel C 图例移至左上空白区并经 view_file 实图复验，曲线与图例零重叠。

## 参考项目与文献

- https://www.cs.jhu.edu/~misha/ReadingSeminar/Papers/Cooley65.pdf
- https://www.semanticscholar.org/paper/A-linear-filtering-approach-to-the-computation-of-Bluestein/2d85353c0c3439664e8ae54c8e37c97110eee39c
- https://docs.scipy.org/doc/scipy/reference/fft.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.fft.fft.html
- https://www.fftw.org/fftw-paper-ieee.pdf
