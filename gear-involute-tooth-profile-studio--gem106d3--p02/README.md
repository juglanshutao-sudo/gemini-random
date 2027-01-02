# 渐开线齿轮齿廓（Involute Gear Tooth Profile）与啮合线工作室

- **项目编号**：`gear-involute-tooth-profile-studio--gem106d3--p02`（Batch 106 / `20270102-gem-106d3` / `P02`）
- **类别**：`A` — 交互式数学几何与动力学实验室
- **入口文件**：`index.html`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 项目概述

交互式渐开线齿轮几何设计器，精确计算基圆半径 r_b = r·cos(α)、渐开线函数 inv(α) = tan(α) - α、弧长 s = ½ r_b t² 与齿顶/齿根圆轮廓，支持实时调节模数、齿数与压力角。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 A（PASS_WITH_FIXES）指出：高齿数或大模数下齿廓可能超出视口边界，且基圆/分度圆/齿顶圆图例说明不足。
4. **V3（修复与复验）**：重构自适应视口缩放算法，增补分度圆、基圆、齿顶圆与压力角啮合线清晰标注，Node.js VM 回归通过。

## 权威参照（≥3）

- [ISO 21771:2007 — Gears: Cylindrical Involute Gears and Gear Pairs](https://www.iso.org/standard/35989.html)
- [MathWorld — Involute of a Circle](https://mathworld.wolfram.com/CircleInvolute.html)
- [MIT 2.75 Precision Machine Design — Involute Gear Geometry](https://ocw.mit.edu/courses/2-75-precision-machine-design-fall-2001/)
