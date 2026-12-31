# Syntractrix of Poleni 波莱尼伴曳物线交互工作室

- **项目 ID**：`syntractrix-poleni-curve-studio--gem52x4--p02`
- **所属批次**：`20261231-gem-52x4`（槽位 `P02`）
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **入口文件**：`index.html`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

交互式呈现 Giovanni Poleni (1729) 伴曳物线 x(t)=a·ln(cot(t/2))-c·cos(t), y(t)=c·sin(t)，动态演示 c<a 光滑单峰、c=a 经典曳物线尖点与 c>a 自交环结相变，并实时比对解析曲率与中心差分数值曲率（最大误差 3.15e-8）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳独立评审意见：将二阶中心差分步长从 h=1e-5 调优至浮点最优步长 h=1e-4，并增加 t-h>0 且 t+h<π 定义域保护，三组预设下解析-数值曲率最大误差由 1.79e-6 降至 3.15e-8。

## 权威参照

- [Wolfram MathWorld — Syntractrix](https://mathworld.wolfram.com/Syntractrix.html)
- [Mathcurve — Syntractrix](https://mathcurve.com/courbes2d.gb/syntractrice/syntractrice.shtml)
- [Wikipedia — Tractrix](https://en.wikipedia.org/wiki/Tractrix)
