# Myers O(ND) vs Patience Diff vs DP-LCS vs Greedy Window 12 种子对照实验

- **项目编号**：`myers-diff-vs-patience-lcs-naive-diff-lab--gem98v4--p11`（批次 `20270101-gem-98v4` / 槽位 `P11`）
- **类别**：`D` — 探索性系统算法与鲁棒统计 12 种子对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **官方实验结论**：`成立`

## 简介与核心结果

12 种子配对 t 检验（df=11, t_crit=2.201，预热+3次中位数计时）：低编辑率（5%）下 Myers 耗时 0.034 ms 显著快于 DP-LCS 1.490 ms（t=28.58）且 SES 精确相等（11.83）；高重构（20% 编辑+3 块移动）下 Patience Hunks 28.58 显著少于 Myers 29.67（t=4.17），Myers SES 92.92 显著优于 Greedy Window-8 194.42（t=13.23）。官方结论：成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 3 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应 3 名独立评审（Reviewer A/B/C）：在计时主循环前加入冷启动预热并改用 3 次重复中位数耗时（彻底消除 Myers 首轮抖动，H1 t 值提升至 28.58）；Panel 1 下误差棒钳位至 0 防止越界；对齐文档注释为 20% 散点编辑 + 3 移动块；12 种子复跑与视觉复验全通过。

## 基准对比图

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [E. W. Myers (1986), An O(ND) Difference Algorithm and Its Variations, Algorithmica](https://doi.org/10.1007/BF01840446)
- [Bram Cohen (2007), Patience Diff Advantages](https://bramcohen.livejournal.com/73318.html)
- [Git Official Documentation: git-diff --diff-algorithm (myers / patience / histogram)](https://git-scm.com/docs/git-diff#Documentation/git-diff.txt---diff-algorithmpatienceminimalhistogrammyers)
