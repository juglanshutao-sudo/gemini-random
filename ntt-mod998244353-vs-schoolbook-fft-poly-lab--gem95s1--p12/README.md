# 数论变换 NTT (mod 998244353) vs 朴素乘法与 Float64 复数 FFT 多项式乘法 12 种子对照实验

- **项目 ID**：`ntt-mod998244353-vs-schoolbook-fft-poly-lab--gem95s1--p12`
- **批次号**：`20270101-gem-95s1`（槽位 `P12`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201，V3 增加预热与 R2 五次平均降噪）：Regime 1 小规模 n=16（30 次）时朴素乘法耗时 0.437±0.014 ms 显著快于 NTT（2.107±0.080 ms, t=78.375）；Regime 2 大规模 n=256 时 NTT 耗时 1.498±0.042 ms 显著快于朴素乘法（3.654±0.166 ms, t=52.322）；Regime 3 大系数（1e8，乘积超 float64 2^53 精度）时 NTT 保持 0.000% 精确无误差，而 Float64 FFT 失配率高达 99.935±0.153%（t=2267.873）。官方结论：有条件成立。

## 探索实验官方结论

- 官方结论标签：**有条件成立**
- 独立评审人数：3 名独立只读评审员
- 基准图表：`benchmark_plot.png`（已视觉检查无遮挡）与 `results.json`

## 独立评审与 V3 复验记录

响应 3 名独立评审（A/B/C）：V3 移除未使用 import cmath、补全空列表边界保护与 assert f2 == ref2、新增预热及 R2 五次平均以降低计时方差并动态绑定图表总标题，12 种子复验与图表视觉检查通过。

## 权威参照（≥ 3 项）

- [J. M. Pollard, The Fast Fourier Transform in a Finite Field (Mathematics of Computation, 1971)](https://www.ams.org/journals/mcom/1971-25-114/S0025-5718-1971-0301966-0/)
- [CP-Algorithms: Fast Fourier Transform & Number Theoretic Transform (mod 998244353)](https://cp-algorithms.com/algebra/fft.html)
- [J. W. Cooley & J. W. Tukey, An Algorithm for the Machine Calculation of Complex Fourier Series (1965)](https://www.ams.org/journals/mcom/1965-19-090/S0025-5718-1965-0178586-1/)
