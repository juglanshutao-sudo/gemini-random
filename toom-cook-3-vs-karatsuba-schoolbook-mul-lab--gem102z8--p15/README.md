# 大整数乘法（Toom-Cook-3 vs Karatsuba vs Schoolbook）12 种子交叉点对照实验

- **批次编号**：`20270102-gem-102z8`（`P15` / `gem102z8`）
- **项目目录**：`toom-cook-3-vs-karatsuba-schoolbook-mul-lab--gem102z8--p15`
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：`V3`（已完成）
- **官方结论标签**：`有条件成立`

## 项目简介

12 种子（Base=10⁴，字长 N∈{64, 192, 512} limbs，即 256 / 768 / 2,048 位十进制整数）探索实验：验证 Toom-Cook-3（Θ(n^1.465)）相对 Karatsuba（Θ(n^1.585)）与 Schoolbook（Θ(n²)）的真实交叉点。实测 N=64 时 Toom-3 因五点求值/插值开销在乘法次数（2361.8 vs 2304.7，t=+5.48）和耗时（0.392 vs 0.383 ms）均不占优；N=192 形成清晰交叉（−3.6% 乘法、−7.4% 耗时，t=−2.77）；N=512 显著领先（−22.3% 乘法 t=−122.91，−18.1% 耗时 t=−21.40）。官方结论：有条件成立。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 3 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：综合 3 名独立评审（Reviewer-A/B/C）提取显式常量 TOOM3_CUTOFF = 24，替换零方差 t_stat 为 JSON 安全 null 并复验 12 种子实验，保持诚实结论“有条件成立”。

## 运行与复验方式

```bash
python3 experiment.py
```

## 权威参照（References）

- [Toom, A. L. (1963): The Complexity of a Scheme of Functional Elements Realizing the Multiplication of Integers (Soviet Math. Dokl.)](https://en.wikipedia.org/wiki/Toom%E2%80%93Cook_multiplication)
- [Bodrato, M. (2007): Towards Optimal Toom-Cook Multiplication for Univariate and Multivariate Polynomials (WAIFI)](https://doi.org/10.1007/978-3-540-73074-3_10)
- [GMP Manual — Multiplication Algorithms (Karatsuba & Toom-3)](https://gmplib.org/manual/Toom-3_002dWay-Multiplication)
