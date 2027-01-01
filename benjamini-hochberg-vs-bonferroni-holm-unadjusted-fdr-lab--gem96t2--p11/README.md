# Benjamini-Hochberg (FDR) vs Bonferroni / Holm / 未校正多重检验 12 种子对照实验

- **项目编号**：`benjamini-hochberg-vs-bonferroni-holm-unadjusted-fdr-lab--gem96t2--p11`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P11`)
- **类别**：`D` — 探索性统计与流式矩阵算法对照实验
- **入口文件**：`experiment.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`3` 名
- **官方实验结论**：`有条件成立`

## 项目概述

12 种子配对 t 检验（m=500, 15% 信号, α=0.05, df=11, t_crit=2.201）：独立检验下 BH-FDR 统计功效 0.453 显著高于 Holm（0.136, t=72.4279），同时实证 FDR 稳控在 0.0415（块正相关 PRDS ρ=0.6 下为 0.0414）；但代价是实证 FWER 高达 0.775（独立）/ 0.519（相关），不适用于零误报合规场景。官方结论：有条件成立。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应 3 名独立评审（A/B/C）：在 benchmark_plot.png 中增补 Empirical FWER 紫柱直观呈现高 FWER 权衡依据，并在 results.json 与文档中明确界定块正相关 PRDS 边界（负/任意相关需 Benjamini-Yekutieli），12 种子复验及图表视觉检查全部通过。

## 实验基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [Y. Benjamini & Y. Hochberg (1995), Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing (JRSS-B)](https://academic.oup.com/jrsssb/article/57/1/289/7035855)
- [Y. Benjamini & D. Yekutieli (2001), The Control of the False Discovery Rate in Multiple Testing Under Dependency (Annals of Statistics)](https://projecteuclid.org/journals/annals-of-statistics/volume-29/issue-4/The-control-of-the-false-discovery-rate-in-multiple-testing/10.1214/aos/1013699998.full)
- [S. Holm (1979), A Simple Sequentially Rejective Multiple Test Procedure (Scandinavian Journal of Statistics)](https://www.jstor.org/stable/4615733)
