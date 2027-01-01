# Sundaram 素数筛 vs 埃拉托色尼（全量/奇数优化）/ 分段筛 / 试除法 12 种子基准实验

- **项目 ID**：`sieve-sundaram-vs-eratosthenes-segmented-trial-lab--gem94r9--p13`
- **批次**：`20270101-gem-94r9`（槽位 `P13` / 分类 `D - 探索性算法与系统基准实验`）
- **入口文件**：`experiment.py`
- **独立评审数**：3 名
- **官方结论**：`部分成立`

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201, N∈[250k,350k]，5 种实现全量素数集精确一致）：Sundaram（5.74ms）因数组减半显著快于朴素全量埃氏筛（8.63ms, 0.67x, t=-8.97），但与内存对齐的奇数优化埃氏筛（5.16ms）统计无显著差异（n.s., t=+1.59, |t|<=2.201），全部筛法大幅领先试除法（103.9ms）；官方结论：部分成立。

## V3 评审修复与复验记录

响应 3 名独立评审（A/B/C）核心修复：重构 verdict_note 按显著性分支，彻底消除此前“快于奇数埃氏筛却以 O(N log N) 解释变慢”的自相矛盾；补录 median_ms，并在 benchmark_plot.png 添加均值±标准差误差棒与 Odd vs Sundaram: n.s. 标注后视觉复核通过。

## 权威参照

- [V. Ramaswami Aiyar, Sundaram's Sieve for Prime Numbers (The Mathematics Student, 1934)](https://en.wikipedia.org/wiki/Sieve_of_Sundaram)
- [M. E. O'Neill, The Genuine Sieve of Eratosthenes (Journal of Functional Programming, 2009)](https://www.cs.hmc.edu/~oneill/papers/Sieve-JFP.pdf)
- [R. Crandall & C. Pomerance, Prime Numbers: A Computational Perspective (Springer, 2005)](https://link.springer.com/book/10.1007/0-387-28979-8)
