# Vose Alias vs 逆 CDF 二分/线性 vs 拒绝采样离散分布多负载探索评测

- **项目编号**：`vose-alias-vs-inverse-cdf-rejection-discrete-lab--gem81d6--p11`
- **所属批次**：`20270101-gem-81d6`（槽位 `P11`，类别 `D`）
- **主入口**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审数**：3
- **状态**：已完成

## 项目简介

12 种子可复现离散采样对照实验，官方结论「有条件成立」：总变差距离 TV<0.025（最大 0.00788）；在 Zipf K=256 静态批量采样（A）中 Vose Alias（2.016ms）显著快于二分逆 CDF（2.326ms, t=-16.38）、线性扫描（11.933ms, t=-76.22）与拒绝采样（94.499ms, t=-47.64）；但在小类别均匀分布（B: K=8, 1.764 vs 1.633ms）与动态频繁重构分布（C: K=256, 5.471 vs 1.344/0.476ms, t=+35.46/+41.05）下因 O(K) 建表开销反而不占优。

## 探索假设与失败判据

- **可证伪假设**：假设 H1–H3：在静态大类别偏斜分布（Zipf K=256）中，Vose Alias 凭借 O(1) 单次采样显著快于二分逆 CDF、线性扫描与拒绝采样；但在小类别均匀分布（K=8）及高频权重更新的动态负载（每轮仅采样少量样本即重建表）下，Vose 的 O(K) 建表开销将抵消其 O(1) 采样优势。
- **失败判据**：若任一算法采样分布与理论分布总变差距离 TV≥0.025，或在 Regime A（Zipf K=256）中 12 种子配对 t 检验（df=11, t_crit=2.201）未观察到 Vose 显著快于所有基线，则假设降级或否证。
- **官方结论**：**有条件成立**
- **基准图表**：![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：三名独立评审（Reviewer-A/B/C）全部给出 PASS：Vose Alias 正确性（TV≤0.00788）、12 种子配对 t 检验（df=11）与有条件成立结论逻辑严密，图表无重叠。

## 权威参考资料

- [Vose (1991) — A Linear Algorithm for Generating Random Numbers with a Given Distribution (IEEE TSE)](https://ieeexplore.ieee.org/document/92917)
- [Walker (1977) — An Efficient Method for Generating Discrete Random Variables with General Distributions (ACM TOMS)](https://dl.acm.org/doi/10.1145/355744.355749)
- [Keith Schwarz — Darts, Dice, and Coins: Sampling from a Discrete Distribution](https://www.keithschwarz.com/darts-dice-coins/)
