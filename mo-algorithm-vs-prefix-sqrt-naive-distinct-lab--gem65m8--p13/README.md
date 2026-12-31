# Mo's Algorithm (Serpentine & Hilbert) vs Unsorted-Slide / Naive-Scan 区间不同元素查询 12 种子探索实验

- **项目编号**：`mo-algorithm-vs-prefix-sqrt-naive-distinct-lab--gem65m8--p13`
- **所属批次**：`20261231-gem-65m8`（槽位 `P13`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

在 N=3000、Q=900、12 种子（301..312）及 36/36 全精确一致性校验下，对比 Mo-Serpentine、Mo-Hilbert、Unsorted-Slide 与 Naive-Scan 在随机长区间、短局部窗口（len≤40）与对抗交替区间下的指针/元素操作数。实测 Mo-Serpentine 在随机长区间（降幅 89.2%）与对抗交替区间（降幅 98.5%）大幅胜出，但在短局部窗口下较 Naive-Scan（17.7k vs 21.1k）仅降 15.9%，未达全场景 >50% 门槛。官方结论：有条件成立。

## 实测验证结果

12 种子（301..312），36/36 精确一致性校验通过；Uniform Random: Mo=96.9k vs Naive=901.0k (-89.2%)；Adversarial Alternating: Mo=19.8k vs Naive=1333.4k (-98.5%)；Short Local: Mo=17.7k vs Naive=21.1k (-15.9%)。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 A、B 评 PASS（36/36 精确一致性与配对 t 检验无误）；评审员 C 评 NEEDS_FIX (MEDIUM)，视觉检查发现 benchmark_plot.png 顶部标题右侧略有裁切，并建议在 mo_beats_long 判定中显式加入 significant_005。
- **V3**：已精简图表标题并调小字号至 fontsize=10.2，同时补齐 significant_005 判定；重跑 12 种子并经视觉复检确认 benchmark_plot.png 居中完整、零裁切、零重叠。官方结论保持“有条件成立”。

## 参考资料

- [CP-Algorithms — Mo's Algorithm (Square Root Decomposition for Offline Range Queries)](https://cp-algorithms.com/data_structures/sqrt_decomposition.html#mos-algorithm)
- [Hilbert, D. (1891) — Über die stetige Abbildung einer Linie auf ein Flächenstück, Mathematische Annalen 38, 459–460](https://doi.org/10.1007/BF01199431)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (CLRS), 4th Ed., MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
