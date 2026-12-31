# 自组织链表启发式 (MTF vs Transpose vs FreqCount vs Static) 多工况探索实验

- **批次 / 槽位**：`20261231-gem-72u6` / `P11`
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（`V3`）
- **独立评审数**：3 名
- **官方结论标签**：`有条件成立`
- **入口文件**：`experiment.py`

## 项目简介

12 种子（20267201–20267212）可复现对比实验（N=64, M=4000）：在突发局部性切换工况下 MTF 平均比较次数 8.0362 显著优于 Transpose (15.9753) 与 FreqCount (18.2780, t=-50.9365)；但在静态 Zipf-1.2 下 FreqCount (10.5007) 显著优于 MTF (13.9529, t=+74.6644)，均匀随机下四者无差异（|t|≤1.1202）。官方结论：有条件成立。

## 实测验证结果

python3 experiment.py 12 种子全通过，verdict=有条件成立，视觉核查 benchmark_plot.png 清晰无重叠。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 独立评审与 V3 修复记录

- **V2 独立评审**：3 名独立评审员（A/B=通过，C=建议修复后通过）：C 指出图表数值标签与误差棒重叠、paired_t 确定性分支未四舍五入、图表标题 Verdict 静态硬编码及 eval_freq_count 应使用 len(init_order)。
- **V3 修复与复验**：将柱状图标签抬升至 v+e+0.7 并放宽 ylim、统一 round(mean_d,6)、图表标题动态绑定 verdict_en、eval_freq_count 改用 len(init_order)，重跑 12 种子并视觉验收图表无重叠。

## 参考资料

- [Sleator, D. D. & Tarjan, R. E. (1985) — Amortized Efficiency of List Update and Paging Rules, CACM 28(2)](https://dl.acm.org/doi/10.1145/2786.2793)
- [Rivest, R. (1976) — On Self-Organizing Sequential Search Heuristics, CACM 19(2)](https://dl.acm.org/doi/10.1145/359997.360000)
- [Wikipedia — Self-organizing list](https://en.wikipedia.org/wiki/Self-organizing_list)
