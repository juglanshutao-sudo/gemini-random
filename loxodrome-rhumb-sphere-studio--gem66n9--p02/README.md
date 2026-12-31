# Loxodrome 恒向线球面导航与测地曲率交互工作室

- **项目编号**：`P02` (`loxodrome-rhumb-sphere-studio--gem66n9--p02`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

纯前端零依赖球面恒向线（Loxodrome / Rhumb Line）交互可视化工作室，精确实现 Mercator 纬度投影 λ(φ)=tan(α)·ln(tan(π/4+φ/2))、闭式弧长 R|Δφ|/cosα、测地曲率 κ_g=tan(φ)sin(α)/R 与切向方位角实时校验（|bearing-α|<=7.3e-11 rad）。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 A 评 PASS：核验 loxodromeLon、exactArcLength、exactGeodesicCurvature 与 bearingAt 在 α∈{30°,60°,78°} 均精确满足 |bearing-α|<=7.3e-11 rad。
- **V3**：复核球面投影与交互参数范围，保持核心数值模型与闭式弧长校验完整一致。

## 权威参照（≥3）

- [MathWorld — Loxodrome (Weisstein, E. W.)](https://mathworld.wolfram.com/Loxodrome.html)
- [Alexander, J. (2004) — Loxodromes: A Rhumb Way to Go, Mathematics Magazine 77(5), 349–356](https://doi.org/10.1080/0025570X.2004.11953279)
- [Snyder, J. P. (1987) — Map Projections: A Working Manual, USGS Professional Paper 1395](https://pubs.usgs.gov/pp/1395/report.pdf)
