# 离散对数 Baby-Step Giant-Step (BSGS) vs Pollard's Rho 与暴力枚举 12 种子对照实验

- **项目 ID**：`bsgs-vs-pollard-rho-brute-dlog-lab--gem95s1--p13`
- **批次号**：`20270101-gem-95s1`（槽位 `P13`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201，V3 补全所有 pow() 模乘计费并在 [1, order-1] 全区间采样）：Regime 1 安全素数 p≈180k–230k 均匀离散对数中 BSGS 仅需 705.8±154.1 次模乘，显著优于 Pollard's Rho（2486.7±1428.2, t=4.299）与暴力枚举（103251.2±67788.2, t=5.252）；Regime 2 小指数局部性 x≤120 时暴力枚举（61.1±30.3）显著快于需预建表的 BSGS（480.0±18.1, t=63.160）；Regime 3 空间占用 Pollard's Rho 恒定 6 个寄存器，远低于 BSGS 的 453.1±18.0 表项（t=86.273）。官方结论：有条件成立。

## 探索实验官方结论

- 官方结论标签：**有条件成立**
- 独立评审人数：3 名独立只读评审员
- 基准图表：`benchmark_plot.png`（已视觉检查无遮挡）与 `results.json`

## 独立评审与 V3 复验记录

响应 3 名独立评审（A/B/C）：V3 新增 pow_counted 完整计入 BSGS 巨步因子及 Pollard's Rho 初始点与验证模幂乘法，将 Regime 1 指数采样扩展至完整 [1, order-1] 并动态绑定图表总标题，12 种子复验及视觉检查通过。

## 权威参照（≥ 3 项）

- [D. Shanks, Class Number, a Theory of Factorization, and Genera (Proc. Symp. Pure Math., 1971)](https://bookstore.ams.org/pspum-20)
- [J. M. Pollard, Monte Carlo Methods for Index Computation (mod p) (Mathematics of Computation, 1978)](https://www.ams.org/journals/mcom/1978-32-143/S0025-5718-1978-0491431-9/)
- [A. J. Menezes, P. C. van Oorschot & S. A. Vanstone, Handbook of Applied Cryptography, Ch. 3](https://cacr.uwaterloo.ca/hac/)
