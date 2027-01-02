# Catalan 三等分角线（Trisectrix of Catalan）三次代数曲线工作室

- **项目编号**：`trisectrix-of-catalan-cubic-studio--gem106d3--p01`（Batch 106 / `20270102-gem-106d3` / `P01`）
- **类别**：`A` — 交互式数学几何与动力学实验室
- **入口文件**：`index.html`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 项目概述

交互式探索 Catalan 三等分角线极坐标方程 r = a / cos³(θ/3) 与参数化三次曲线 y² = x²(x/a - 1)（平移形式），实时可视化闭环面积 (24√3/5)a²、焦点切线包络与三等分角几何构造。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 A（PASS_WITH_FIXES）指出：固定画布缩放比例在较大参数 a 下易导致曲线闭环裁剪，且缺少关键特征点（节点/顶点）动态标注。
4. **V3（修复与复验）**：引入基于参数 a 的自适应画布缩放与边距保护，补齐闭环面积公式与关键特征点标注，经 Node.js VM 静态与运行时验证通过。

## 权威参照（≥3）

- [MacTutor History of Mathematics — Trisectrix of Catalan](https://mathshistory.st-andrews.ac.uk/Curves/Catalan/)
- [MathWorld — Catalan's Trisectrix](https://mathworld.wolfram.com/CatalansTrisectrix.html)
- [Mathcurve — Trisectrice de Catalan (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/catalan/catalan.shtml)
