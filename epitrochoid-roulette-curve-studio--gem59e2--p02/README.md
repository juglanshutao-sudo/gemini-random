# 外摆线簇 Epitrochoid 滚动轨迹与格林面积工作室

- **项目 ID**：`epitrochoid-roulette-curve-studio--gem59e2--p02`
- **所属批次**：`20261231-gem-59e2`（P02）
- **分类**：A · 经典代数曲线与微分几何交互工作室
- **入口文件**：`index.html`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

离线交互式研究外摆线簇 Epitrochoid（含短幅光滑波瓣、标准尖点外摆线与长幅自交环），实时计算解析曲率 κ(θ)、闭合格林定理精确代数面积并与 2400 段 Simpson 数值积分实时比对（相对误差 ≤ 3.62e-16）。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS_WITH_FIXES：格林解析面积与 Simpson 积分一致（rel_err ≤ 5.12e-16），指出 `setPreset(R, r, d)` 存在未使用的冗余形参 `r`。
- **V3**：清理 `setPreset(R, d)` 冗余形参并同步所有预设按钮调用；Node VM 复验相对误差 3.62e-16。

## 权威参照（≥ 3 项）

- [MathWorld — Epitrochoid](https://mathworld.wolfram.com/Epitrochoid.html)
- [Wikipedia — Epitrochoid (Parametric & Area Formula)](https://en.wikipedia.org/wiki/Epitrochoid)
- [do Carmo, M. P. (1976) — Differential Geometry of Curves and Surfaces](https://www.pearson.com/en-us/subject-catalog/p/differential-geometry-of-curves-and-surfaces/P200000006266)
