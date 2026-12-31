# Double Hashing 双重散列 vs Linear / Quadratic / Separate Chaining 高负载探查 12 种子探索实验

- **项目编号**: `double-hashing-vs-linear-quad-chaining-hash-lab--gem68q2--p15`（批次 `20261231-gem-68q2` · 槽位 `P15`）
- **类别**: D · 探索研发与多基线算法实证实验室
- **入口文件**: `experiment.py`
- **探索研发**: 是（官方结论：**部分成立**）
- **真实需求证据**: 否
- **独立评审人数**: 3 名（真实独立子智能体代码与数据核验）

## 项目简介

在质数表长 m=4,099、负载因子 α∈{0.50,0.70,0.85,0.92} 与 12 组独立随机种子（100..111）上对比 Double Hashing 与 Linear Probing、Quadratic Probing、Separate Chaining 的失败查找平均探查次数。α=0.85 时 Double Hashing（6.619 次）较 Linear Probing（19.48 次）下降 66.02%（t=-23.3855）并显著优于 Quadratic Probing（7.526 次，t=-8.8471），但显著落后于 Separate Chaining（1.841 次，t=86.7283）。官方结论：部分成立。

## 实证图表

![Benchmark Plot](benchmark_plot.png)

完整 12 种子原始数据与配对 t 检验（`df=11, t_crit=2.201`）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 三名独立评审员（A/B/C）评 PASS_WITH_FIXES / PASS：核验 12 种子配对检验与官方结论（部分成立）严密无误，指出 bench_open 插入循环缺少静默失败保护，且左子图线性纵轴因 LinearProbing 在 α=0.92 飙升压缩了低探查曲线的视觉区分度。
- **V3**: 在 bench_open 插入循环添加 for-else RuntimeError 保护，并将左子图纵轴升级为对数刻度（log scale）；复跑 12 种子实验并视觉复检 benchmark_plot.png，四条曲线清晰分离、官方结论（部分成立）稳健复现。

## 权威参考资料

- [Knuth, D. E. (1998) — TAOCP Vol. 3: Sorting and Searching, §6.4 Hashing (2nd ed.)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (CLRS 4th ed.), Chapter 11: Hash Tables](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Guibas, L. J. & Szemerédi, E. (1978) — The Analysis of Double Hashing, Journal of Computer and System Sciences 16(2), 226–274](https://doi.org/10.1016/0022-0000(78)90046-6)
