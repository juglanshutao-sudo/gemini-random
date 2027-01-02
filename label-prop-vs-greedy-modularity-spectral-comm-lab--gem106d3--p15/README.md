# 异步标签传播（LPA）vs 贪心模块度 / 递归谱二分社区发现 12 种子相变坍塌探索实验

- **项目编号**：`label-prop-vs-greedy-modularity-spectral-comm-lab--gem106d3--p15`（Batch 106 / `20270102-gem-106d3` / `P15`）
- **类别**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **探索研发项目**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`成立`
- **当前状态**：`V3 已完成`

## 项目概述

12 种子（SBM 混合参数 μ=0.10/0.25/0.40 与 Ring-of-Cliques）对照实验：在低混合度 SBM(μ=0.10) 上，异步 LPA 以 NMI=1.0000 精确恢复社区且比贪心模块度快 11.72×（t=95.147）；但在高混合度 SBM(μ=0.40) 上 LPA 发生典型全网单标签相变坍塌（NMI 骤降至 0.0771），显著落后于谱二分（NMI=0.5739, t=6.947）与贪心模块度（NMI=0.6968, t=10.478）。官方结论：成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：3 名独立评审（A/B=PASS，C=PASS_WITH_FIXES）指出：`detect_random` 基线应按 regime 独立派生随机种子避免跨工况耦合，并建议补充 LPA 相对贪心模块度在 μ=0.40 的配对 t 检验。
4. **V3（修复与复验）**：为 `detect_random` 增加按 regime 独立的确定性种子偏移，补齐 `t_stat_nmi_greedy_minus_lpa_mu040`（t=10.478），重跑 12 种子实验并复核图表无重叠。

## 权威参照（≥3）

- [Raghavan, U. N., Albert, R. & Kumara, S. (2007) — Near Linear Time Algorithm to Detect Community Structures (Phys. Rev. E)](https://arxiv.org/abs/0709.2938)
- [Clauset, A., Newman, M. E. J. & Moore, C. (2004) — Finding Community Structure in Very Large Networks (Phys. Rev. E)](https://arxiv.org/abs/cond-mat/0408187)
- [Newman, M. E. J. (2006) — Modularity and Community Structure in Networks (PNAS)](https://www.pnas.org/doi/10.1073/pnas.0601602103)
