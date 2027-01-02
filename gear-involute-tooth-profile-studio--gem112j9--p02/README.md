# 渐开线齿轮齿廓（Involute of a Circle）参数化与曲率弧长交互工作室

- **项目编号**：`gear-involute-tooth-profile-studio--gem112j9--p02`
- **所属批次**：`20270102-gem-112j9`（槽位 `P02`）
- **分类**：`A` — 数学曲线与解析几何交互可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

纯前端 Canvas 交互工作室，构建基圆渐开线齿廓 x(t)=r_b(cos t + t·sin t), y(t)=r_b(sin t − t·cos t)，支持 14.5°/20°/25° 压力角预设、渐开线函数 inv(α)=tan α−α 计算、展角切线绳动态绘制以及精确弧长 L=½r_b t² 与解析曲率 κ=1/(r_b t) 的数值双验。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（A）给出 PASS_WITH_FIXES：弧长与曲率解析/数值误差均通过核验；指出 numArcLen 中存在未使用的局部变量 speed，且固定 scale=72 在高 r_b/t 下会超出画布边界。
- **V3**：移除冗余局部变量 speed，改为基于 r_b·√(1+3.4²) 的自适应画布缩放，避免高参数裁切。

## 权威参照（≥3）

- [MathCurve — Involute of a Circle (Développante de cercle)](https://mathcurve.com/courbes2d.gb/developpantedecercle/developpantedecercle.shtml)
- [Wolfram MathWorld — Circle Involute](https://mathworld.wolfram.com/CircleInvolute.html)
- [ISO 21771:2007 — Gears: Cylindrical involute gears and gear pairs](https://www.iso.org/standard/35988.html)
