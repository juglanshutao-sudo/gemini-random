# 双龙分形（Twindragon）与回旋曲线/科纽螺线（Clothoid/Cornu）工作室

- **项目 ID**：`twindragon-clothoid-cornu-spiral-studio--gem26a3--p01`
- **所属批次**：`20261230-gem-26a3`（槽位 `P01`）
- **类别**：`A` — 交互式数学/几何/物理可视化
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`index.html`

## 简介

交互式探索双龙分形（两段海维龙拼接，精确面积 1.0000，边界 Hausdorff 维数 1.523627086）与菲涅耳积分科纽螺线（自适应步数复合辛普森求积，双收敛极限 (±0.5, ±0.5) 与线性曲率 κ=πs）。

## V2 独立评审与 V3 修复复验

独立评审 #1 确认双龙面积 1.0000 与边界 Hausdorff 维数 1.523627086 精确无误，指出大 t_max 下固定 N=200 辛普森求积第 5 位小数存在 3.13e-5 偏差；V3 已升级为按 t² 自适应步数 N=max(200, ceil(24t²)·2) 并通过 node --check。

## 权威参考资料

- [Twindragon — Wolfram MathWorld](https://mathworld.wolfram.com/Twindragon.html)
- [Euler spiral (Clothoid / Cornu spiral) — Wikipedia](https://en.wikipedia.org/wiki/Euler_spiral)
- [Fresnel integral — NIST DLMF](https://dlmf.nist.gov/7.2)
