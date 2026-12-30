# 圣甲虫六次曲线（Scarabaeus）极坐标与解析积分工作室

- **项目编号**：`scarabaeus-sextic-curve-studio--gem35d2--p02`
- **批次与槽位**：`20261231-gem-35d2` / `P02`（类别 A：交互式几何曲线与混沌动力系统）
- **入口文件**：`index.html`
- **独立评审份数**：1
## 摘要

交互式探索圣甲虫六次极坐标曲线 r(t) = b cos(2t) - a cos(t)，实时对比解析积分 pi/2(a^2+b^2) 与 Simpson 数值积分（N=400，误差 <=3.55e-15）及最大极径 |a|+|b|。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #1 核验极坐标方程、解析积分误差（<=3.55e-15）及全参数范围画布包络，判定 PASS。
- **V3**：通过 Node vm.Script 校验并补齐文档与元数据。

## 权威参照

- [MathCurve — Scarabaeus (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/scarabee/scarabee.shtml)
- [Wolfram MathWorld — Scarabaeus](https://mathworld.wolfram.com/Scarabaeus.html)
- [MacTutor History of Mathematics — Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
