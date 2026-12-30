# 探索研发：FFT Cooley-Tukey vs Bluestein Chirp-Z vs Naive DFT 素数/2次幂基准实验室

- **项目 ID**：`fft-cooley-tukey-vs-bluestein-dft-lab--gem18e5--p13`
- **所属批次**：`20261230-gem-18e5`（槽位 `P13`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`成立`**

## 项目简介

12 种子可复现实验对比预计算旋转因子表 Naive DFT、迭代 Radix-2 Cooley-Tukey、Bluestein Chirp-Z 与 NumPy FFT 在 2 次幂（N=512）与大素数（N=509）长度上的复数乘法量、加速比与数值误差。

## 使用与验证

运行 `python3 fft_bench_lab.py --self-test` 校验各算法与 NumPy FFT 误差，运行 `python3 fft_bench_lab.py` 复现 12 种子基准并生成图表。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审确认核心结论成立，但评审 #2/#3 指出 V1 的 naive_dft 在内层循环实时调用 cmath.exp 带来非算法常数惩罚，建议预计算旋转因子表以提升基线公平性。
- **V3**：在 naive_dft 中改为预计算单位根旋转因子表（消除内层 cmath.exp 偏差）并重跑 12 种子实验：H1（N=512）Cooley-Tukey 复乘占比 0.88%（≤5%）、加速 40.94×（≥15.0×）、最大误差 5.74e-13（≤1e-10）；H2（素数 N=509）Bluestein 加速 5.39×（≥4.0×）、最大误差 2.43e-12（≤1e-10），全部达标，官方结论定为「成立」。

## 权威参照（≥3）

- [Cooley & Tukey (1965) — An Algorithm for the Machine Calculation of Complex Fourier Series](https://www.ams.org/journals/mcom/1965-19-090/S0025-5718-1965-0178586-1/)
- [L. I. Bluestein (1970) — A Linear Filtering Approach to the Computation of Discrete Fourier Transform](https://ieeexplore.ieee.org/document/1162132)
- [NumPy fft.fft Official Documentation (PocketFFT)](https://numpy.org/doc/stable/reference/generated/numpy.fft.fft.html)
