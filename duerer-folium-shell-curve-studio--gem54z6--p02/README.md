# Dürer's Shell Curve 丢勒贝壳四次曲线交互工作室

- **项目编号**：`duerer-folium-shell-curve-studio--gem54z6--p02`
- **所属批次**：`20261231-gem-54z6`（槽位 `P02`）
- **分类**：A · 经典几何曲线与非线性混沌动力系统交互实验室
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`index.html`

## 项目简介

基于丢勒 1525 年机械作图法实现的四次贝壳曲线交互工作室，内置精确隐式残差校验 (b²-y²+xy)²=(b²-y²)(x+y-a)²（全预设最大残差 ≤ 2.84e-14）与数值曲率探针。

## 验证与复测结果

- Node VM 与 Python 双重校验：全 3 组预设参数及 5 个采样点 q 下隐式残差最大 2.84e-14。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 A 意见：同步副标题为精确推导的隐式四次方程 (b²-y²+xy)²=(b²-y²)(x+y-a)²、清理未渲染的 $ 定界符与草稿注释，并在 curvatureFD() 中补充空值保护。

## 权威参照

- [MacTutor History of Mathematics — Dürer's Shell Curves](https://mathshistory.st-andrews.ac.uk/Curves/Durers/)
- [Wolfram MathWorld — Dürer's Conchoid](https://mathworld.wolfram.com/DuerersConchoid.html)
- [Dürer, A. (1525) — Underweysung der Messung](https://en.wikipedia.org/wiki/D%C3%BCrer%27s_shell_curve)
