# Pollard-Rho (Floyd & Brent) vs Fermat 平方差 / Trial Division 整数分解 12 种子多工况探索实验

- **项目编号**：`pollard-rho-vs-trial-fermat-brent-factor-lab--gem65m8--p15`
- **所属批次**：`20261231-gem-65m8`（槽位 `P15`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`已否证`

## 项目简介

在 12 种子（401..412）与 3,456 次全因子乘积验证下，以统一迭代/试除步数对比 Pollard-Rho-Floyd、Pollard-Rho-Brent、Fermat-DiffSq 与 Trial-Division 在均衡 30 位半素数、近因子半素数（|p−q|≤400）与小因子半素数下的效率。实测单一算法全局最优假设被否证：均衡 30 位下 Brent（292.51 步）显著胜于 Floyd（380.41 步）与 Trial（14,349.72 步）；近因子下 Fermat 仅需 1.0 步即命中；小因子下 Pollard-Rho 与试除法均在百步内完成。官方结论：已否证。

## 实测验证结果

12 种子（401..412），3,456 次分解乘积 100% 验真；Balanced 30-bit: Brent=292.51 vs Floyd=380.41 vs Trial=14349.72；Close-Factor: Fermat=1.0 步绝对领先；Small-Factor: Brent=45.51。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 B、C 评 PASS（图表清晰、3,456 次分解全部验真、已否证结论诚实）；评审员 A 评 NEEDS_FIX (MEDIUM)，指出 factor_fermat 缺少对 n≡2 mod 4 与素数的终止边界保护，直接调用可能死循环。
- **V3**：已在 factor_fermat 中新增 n<=3、n%2==0、a*a==n 及 a<=(n+1)//2 上界保护；复验 factor_fermat(10)=(2, 1) 与素数 factor_fermat(101)=(101, 41) 均安全终止，重跑 12 种子（3,456 次分解全部验真）完全复现。官方结论保持“已否证”。

## 参考资料

- [Pollard, J. M. (1975) — A Monte Carlo Method for Factorization, BIT Numerical Mathematics 15(3), 331–334](https://doi.org/10.1007/BF01933667)
- [Brent, R. P. (1980) — An Improved Monte Carlo Factorization Algorithm, BIT Numerical Mathematics 20(2), 176–184](https://doi.org/10.1007/BF01933190)
- [Crandall, R. & Pomerance, C. (2005) — Prime Numbers: A Computational Perspective, 2nd Ed., Springer](https://doi.org/10.1007/0-387-28979-8)
