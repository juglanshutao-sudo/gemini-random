# Patience Diff vs Myers O(ND) 与 DP-LCS 变更块碎片率对照实验

- **项目 ID**: `patience-diff-vs-myers-dp-lcs-diff-lab--gem109g6--p12`
- **批次 / 槽位**: `20270102-gem-109g6` / `P12`
- **类别**: `D` (探索研发与统计对照实验)
- **入口文件**: `experiment.py`
- **独立评审人数**: `3`
- **官方实验结论**: `有条件成立`
- **当前阶段**: `V3 (已完成)`

## 项目概述

12 独立种子双工作负载对照实验：在含重复样板括号的结构化代码重构中，Patience Diff 显著减少变更块碎片（4.00 vs Myers 6.25 hunks，t=3.65），代价是更长编辑脚本（23.50 vs 17.83 edits，t=-2.51）；在 6 字符随机序列中因缺乏唯一锚点回退至 Myers（t=1.48，无显著优势）。官方结论：【有条件成立】。

## 实验基准图表

![Benchmark Plot](./benchmark_plot.png)

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用 3 名独立评审修复：修正 gen_structured_code 过时注释；补充 DP_LCS vs Patience 的 edits 配对 t 检验；在 results.json 与图表标题中明确披露 hunk 碎片率与编辑脚本长度的权衡及随机序列回退机制。

## 权威参照

- [Eugene W. Myers (1986): An O(ND) Difference Algorithm and Its Variations (Algorithmica)](https://doi.org/10.1007/BF01840446)
- [Bram Cohen (2007): Patience Diff Advantages](https://bramcohen.livejournal.com/73318.html)
- [Git Documentation: git-diff --patience & --histogram](https://git-scm.com/docs/git-diff)
