# 模平方根 Tonelli-Shanks vs Cipolla 与 p≡3(mod 4) 闭式解 12 种子对照实验

- **项目 ID**：`tonelli-shanks-vs-cipolla-brute-modsqrt-lab--gem95s1--p15`
- **批次号**：`20270101-gem-95s1`（槽位 `P15`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201，48-bit 素数，V3 修复非二次剩余/n=0/p=2 死循环并启用 Karatsuba F_p² 算术）：Regime 1 低 2-adic 赋值 v₂(p-1)=2 时 Tonelli-Shanks 仅需 355.6±17.9 次模乘，显著优于 Cipolla（507.1±35.0, t=23.041）；Regime 2 高 2-adic 赋值 v₂(p-1)=36 时 Tonelli-Shanks 内层循环退化至 631.5±59.3，显著劣于 Cipolla（371.9±25.2, t=14.849，同时在 results.json 如实记录高 v₂ 伴随低汉明重混杂效应）；Regime 3 p≡3(mod 4) 闭式解仅 140.2±5.7，远胜 Cipolla（491.7±22.1, t=58.831）。官方结论：有条件成立。

## 探索实验官方结论

- 官方结论标签：**有条件成立**
- 独立评审人数：3 名独立只读评审员
- 基准图表：`benchmark_plot.png`（已视觉检查无遮挡）与 `results.json`

## 独立评审与 V3 复验记录

响应 3 名独立评审（Reviewer-A NEEDS_FIX / Reviewer-B FAIL / Reviewer-C）：V3 彻底修复非二次剩余、n=0 与 p=2 导致的死循环缺陷（Euler 判据提前返回 None/0）、消除 pow_counted 末尾多余平方、升级 Cipolla 为 Karatsuba F_p² 乘/平方算术、补充边界断言测试并在 results.json 诚实记录 Regime 2 汉明重混杂说明，12 种子复验及图表视觉检查全部通过。

## 权威参照（≥ 3 项）

- [D. Shanks, Five Number-Theoretic Algorithms (Proc. 2nd Manitoba Conf. Numerical Math., 1973)](https://en.wikipedia.org/wiki/Tonelli%E2%80%93Shanks_algorithm)
- [M. Cipolla, Un metodo per la risoluzione della congruenza di secondo grado (Rend. Accad. Sci. Fis. Mat. Napoli, 1903)](https://en.wikipedia.org/wiki/Cipolla%27s_algorithm)
- [H. Cohen, A Course in Computational Algebraic Number Theory (Springer GTM 138, 1993)](https://link.springer.com/book/10.1007/978-3-662-02945-9)
