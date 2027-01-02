# Rosenzweig-MacArthur 捕食者-被捕食者富营养化悖论与 Hopf 分岔实验室

- **项目 ID**: `rosenzweig-macarthur-predator-prey-lab--gem114m1--p09`
- **所属批次**: `20270102-gem-114m1`（槽位 `P09`）
- **分类**: A. 数学几何与混沌动力学可视化
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

交互式 Rosenzweig-MacArthur 生态动力学相平面与零倾线工作室，精确解析计算 Hopf 分岔临界承载力 K_H，直观展示提高环境承载力 K 如何使稳定共存平衡点失稳并进入大幅极限环振荡（富营养化悖论）。

## 运行与验证

在浏览器中打开 `index.html`

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #1 意见，将 pHopf 回调中的隐式 DOM 全局变量替换为显式 document.getElementById(...)，并通过 verify_rm.py 复验 K_crit=0.833333 与极限环振幅增长。

## 权威参照

- [Rosenzweig, M. L. & MacArthur, R. H. (1963) — Graphical Representation and Stability Conditions of Predator-Prey Interactions, The American Naturalist 97(895): 209–223](https://www.jstor.org/stable/2458702)
- [Rosenzweig, M. L. (1971) — Paradox of Enrichment: Destabilization of Exploitation Ecosystems in Ecological Time, Science 171(3969): 385–387](https://www.science.org/doi/10.1126/science.171.3969.385)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed., Westview Press)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
