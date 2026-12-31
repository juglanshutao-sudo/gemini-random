# Introselect vs 朴素 Quickselect / HeapSelect / 全排序中位数选择 12 种子探索实验

- **项目编号**：`P13` (`introselect-vs-quickselect-heapselect-sort-lab--gem66n9--p13`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`run_experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

在 12 组随机种子（301..312，N=2,500，k=1250）均匀随机与近有序对抗输入下，对比 Introselect（三数取中+深度超限 BFPRT 回退）与朴素 Quickselect、HeapSelect 及 C Timsort。实测对抗输入下 Introselect（0.183 ms）较朴素 Quickselect（91.202 ms, t=-99.759）提速近 500×，随机输入显著快于 HeapSelect（0.391 vs 0.516 ms, t=-6.147），但受限于解释器开销慢于 C Timsort（0.210 ms, t=+9.419）。官方结论：有条件成立。

## 官方实验结论

- **官方结论标签**：`有条件成立`
- **实验产物**：`results.json`、`benchmark_plot.png`（12 种子可复现实验 + 配对 $t$ 检验 `df=11, t_crit=2.201` + 3 名独立评审交叉复核）

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：3 名独立评审员（A/B/C）交叉评审均评 PASS_WITH_MINOR_FIXES：确认图表与数据一致，建议 introselect 补齐空数组与越界 k 校验、修正 docstring 中全排序基线名称为 C Timsort，并记录 BFPRT 回退触发次数与近有序对抗适用范围。
- **V3**：已补齐空/越界守卫、修正 docstring、在 results.json 显式记录 bfprt_fallback_invocations 与对抗范围说明并重跑 12 种子复验通过，结论保持「有条件成立」。

## 权威参照（≥3）

- [Musser, D. R. (1997) — Introspective Sorting and Selection Algorithms, Software: Practice and Experience 27(8), 983–993](https://doi.org/10.1002/(SICI)1097-024X(199708)27:8<983::AID-SPE117>3.0.CO;2-%23)
- [Blum, M., Floyd, R. W., Pratt, V., Rivest, R. L., & Tarjan, R. E. (1973) — Time Bounds for Selection, JCSS 7(4), 448–461](https://doi.org/10.1016/S0022-0000(73)80033-9)
- [Hoare, C. A. R. (1961) — Algorithm 65: Find (Quickselect), Communications of the ACM 4(7), 321–322](https://doi.org/10.1145/366622.366647)
