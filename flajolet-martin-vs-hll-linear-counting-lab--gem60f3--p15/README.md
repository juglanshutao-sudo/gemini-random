# Flajolet-Martin (PCSA) vs HyperLogLog 与 Linear Counting 基数估计 12 种子探索实验

- **项目编号**：`flajolet-martin-vs-hll-linear-counting-lab--gem60f3--p15`（20261231-gem-60f3 · P15）
- **所属类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`有条件成立`
- **当前状态**：已完成（V3）

## 项目简介

在 12 种子 × 3 基数规模（Low N=30、Medium N=1,000、High N=20,000，含 1.5× 重复元素流）下对照 FM-PCSA (m=64, 256B)、HyperLogLog (m=64 含小基数修正, 48B) 与 Linear Counting (512b, 64B)。HLL 以 48B（仅 PCSA 的 18.75% 空间）在低基数完胜 PCSA（9.85% vs 224.87%, t=98.558）且在高基数彻底避免 LC 饱和崩溃（8.65% vs 84.03%, t=-50.185）；但在中基数 N=1,000 下 PCSA (5.84%) 与 LC (4.17%) 显著优于 HLL (14.63%)，低基数下 LC (2.36%) 最优。官方结论：有条件成立。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：3 名独立评审员（A/B/C）评定 PASS_WITH_MINOR：评审员 C 逐比特复现全部统计量，同时指出 `ax2.boxplot(..., labels=...)` 触发 Matplotlib 弃用警告、存在未使用的 `import random`、注释误写 `2x duplicates` 以及 PCSA/LC 共享哈希低位。
- **V3（修复复验）**：替换 `labels=` 为 `tick_labels=` 消除全部弃用警告，引入按算法名域分离的 `hash64(seed, algo, item)`，修正注释为 `1.5x duplicates` 并在面板 1 图例补齐字节预算（256B/48B/64B），重跑零警告并通过图表视觉验收。

## 复验结果

运行 `python3 -W default experiment.py` 零警告通过，12 种子结果更新至 `results.json` 且 `benchmark_plot.png` 视觉清晰无遮挡。

## 权威参照（≥3）

- [Flajolet, P. & Martin, G. N. (1985) — Probabilistic Counting Algorithms for Data Base Applications (PCSA), JCSS 31(2):182–209](https://www.sciencedirect.com/science/article/pii/0022000085900418)
- [Flajolet, P., Fusy, É., Gandouet, O., & Meunier, F. (2007) — HyperLogLog: the analysis of a near-optimal cardinality estimation algorithm, DMTCS AH:127–146](https://dmtcs.episciences.org/3545)
- [Whang, K.-Y., Vander-Zanden, B. T., & Taylor, H. M. (1990) — A Linear-Time Probabilistic Counting Algorithm for Database Applications, ACM TODS 15(2):208–229](https://dl.acm.org/doi/10.1145/78922.78925)
