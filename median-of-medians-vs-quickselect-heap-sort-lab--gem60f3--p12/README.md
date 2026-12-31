# 确定性 BFPRT (Median-of-Medians) vs Quickselect、定长堆与 Timsort 12 种子探索实验

- **项目编号**：`median-of-medians-vs-quickselect-heap-sort-lab--gem60f3--p12`（20261231-gem-60f3 · P12）
- **所属类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`有条件成立`
- **当前状态**：已完成（V3）

## 项目简介

在 N=1,500、12 种子 × 3 工况下用统一 `TrackedItem` 精确比较计数与预热中位数 5 次计时实测 5 种选择算法。在对抗有序输入下，BFPRT 彻底消除首元枢轴 Quickselect 的 O(n²) 退化（9,931.7 vs 866,791.2 次比较 t=-9.433；0.182 vs 8.628 ms t=-9.338）；但因高常数开销，其在随机均匀与小 Top-k 工况显著慢于随机 Quickselect（8,715.2/4,252.7 次）、定长最大堆（7,467.4/1,839.9 次）及 C 实现 Timsort（0.095/0.0074/0.094 ms）。官方结论：有条件成立。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：3 名独立评审员（A/B/C）评定 PASS_WITH_FIXES：评审员 C 指出 V1 存在比较计数口径不统一（堆/小数组用公式估算而非真实计数）、`sort_select` 未纳入正式对比以及单次 wall-clock 计时存在系统抖动。
- **V3（修复复验）**：引入 `TrackedItem` 统一精确记录全部 5 种算法（含 `Full Timsort`）的真实元素比较次数，并在原始整型数组上采用“1 次预热 + 5 次中位数”计时重跑实验，更新 `results.json` 与双面板对数图表并视觉验收通过。

## 复验结果

运行 `python3 -W default experiment.py` 零警告通过，所有 5 种算法在 12 种子 × 3 工况下输出严格一致且 `benchmark_plot.png` 视觉清晰。

## 权威参照（≥3）

- [Blum, M., Floyd, R. W., Pratt, V., Rivest, R. L., & Tarjan, R. E. (1973) — Time Bounds for Selection, JCSS 7(4):448–461](https://www.sciencedirect.com/science/article/pii/S0022000073800339)
- [Hoare, C. A. R. (1961) — Algorithm 65: Find (Quickselect), CACM 4(7):321–322](https://dl.acm.org/doi/10.1145/366622.366647)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (CLRS 4th Ed.), Chapter 9: Medians and Order Statistics](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
