# 探索实验室：图社区发现算法对比（两阶段 Louvain vs LPA vs Girvan-Newman vs 谱二分）

- **项目 ID**：`community-louvain-lpa-girvan-newman-lab--gem27b4--p15`
- **所属批次**：`20261230-gem-27b4`（槽位 `P15`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **当前阶段**：`V3`（已完成，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

跨 12 随机种子在清晰 SBM（p_in=0.55, p_out=0.04）与强混叠模糊 SBM（p_in=0.35, p_out=0.14）上对比完整两阶段 Louvain、异步 LPA、Girvan-Newman 与 Fiedler 谱二分：清晰 SBM 上两阶段 Louvain 达 NMI=0.9825 领先 LPA 0.9661（H1 成立）且比 Girvan-Newman 快 103.96×（H2 成立）；但强混叠模糊 SBM 上仅 NMI=0.3085 < 0.70（H3 证伪），诚实结论「部分成立」。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`（已执行视觉核查，12 随机种子 `2701..2712` 可完全复现）。

## 复现与验证

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 3 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #1 与 #2 均指出 1 个 MAJOR（V1 Louvain 仅实现 Phase 1 局部移动、缺少 Phase 2 超级节点粗化，导致清晰 SBM 停滞于 0.9255）；V3 已补全标准 Blondel 两阶段粗化并重跑 12 种子，清晰 SBM NMI 跃升至 0.9825（H1 翻转为 True，提速 103.96×），模糊 SBM 仍为 0.3085（H3=False），视觉复查新图表后维持诚实结论「部分成立」。

## 权威参照（≥ 3 项）

- [Blondel, V. D., Guillaume, J.-L., Lambiotte, R. & Lefebvre, E. (2008). Fast unfolding of communities in large networks. JSTAT](https://doi.org/10.1088/1742-5468/2008/10/P10008)
- [Girvan, M. & Newman, M. E. J. (2002). Community structure in social and biological networks. PNAS](https://doi.org/10.1073/pnas.122653799)
- [Raghavan, U. N., Albert, R. & Kumara, S. (2007). Near linear time algorithm to detect community structures (LPA). Phys. Rev. E](https://doi.org/10.1103/PhysRevE.76.036106)
