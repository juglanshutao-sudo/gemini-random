# 自组织线性表：Move-to-Front vs Transpose、Freq-Count 与 Static-Opt 探索实验

- **项目编号**：`move-to-front-vs-transpose-count-list-lab--gem57c9--p12`（批次 `20261231-gem-57c9` · 槽位 `P12`）
- **分类**：D · 探索研发与多基线统计基准实验
- **阶段与状态**：`V3` · 已完成
- **独立评审**：3 名独立只读子智能体评审完成
- **官方结论标签**：`成立`

## 简介

在 3 类访问分布（Zipf-1.2、Locality-Burst、Uniform）× N=256, Q=8,000 × 12 种子上对比 MTF、Transpose、Freq-Count 与事后有限样本 Static-Opt。官方结论：成立（Locality-Burst 上 MTF 17.432 次探测大幅领先 Freq-Count 57.130 与 Transpose 106.102；静态 Zipf-1.2 上 Freq-Count 29.387 显著优于 MTF 38.279；Uniform 上在线策略均收敛至理论值 (N+1)/2 = 128.5）。

## 核心说明与复现

- 官方结论：**成立**（`N=256, Q=8,000`, 12 种子, `df=11, t_crit=2.201`）。
- 关键实测（均值线性探测次数）：
  - `Locality-Burst`：MTF `17.432` ≪ Static-Opt `52.719` < Freq-Count `57.130` < Transpose `106.102`。
  - `Zipf-1.2`：Static-Opt `25.337` < Freq-Count `29.387` < MTF `38.279` < Transpose `59.963`。
  - `Uniform`：三种在线启发式均约 `128.6`（理论期望 `128.5`），有限样本事后最优 `Static-Opt` 因 8,000 次抽样经验频次起伏为 `115.765`。
- 复现命令：`python3 experiment.py`

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 3 名独立只读评审员审阅。
- **V3**：采纳独立评审员 A/B/C 意见：将 `benchmark_plot.png` 柱顶数值标签上移至 `mean + std + 2.5` 并提高 y 轴顶部留白（`1.22×`）彻底消除与误差棒须线碰撞；在文档中明确说明 `Static-Opt` 为有限样本经验频率事后最优（Uniform 下因抽样波动为 115.8 < 128.5）；复跑 12 种子并视觉复验图表通过。

## 参考资料

- [Sleator, D. D. & Tarjan, R. E. (1985) — Amortized Efficiency of List Update and Paging Rules, Communications of the ACM 28(2)](https://doi.org/10.1145/2786.2793)
- [Rivest, R. (1976) — On Self-Organizing Sequential Search Heuristics, Communications of the ACM 19(2)](https://doi.org/10.1145/359997.360000)
- [Albers, S. & Westbrook, J. (1998) — Self-Organizing Data Structures, Online Algorithms: The State of the Art, LNCS 1442](https://doi.org/10.1007/BFb0029563)
