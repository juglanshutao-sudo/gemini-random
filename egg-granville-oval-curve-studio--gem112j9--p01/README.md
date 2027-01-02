# Granville's Egg Curve 格兰维尔蛋形四次曲线交互几何与解析面积工作室

- **项目编号**：`egg-granville-oval-curve-studio--gem112j9--p01`
- **所属批次**：`20270102-gem-112j9`（槽位 `P01`）
- **分类**：`A` — 数学曲线与解析几何交互可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

纯前端 Canvas 交互几何工作室，实时绘制 Granville 蛋形四次曲线 x²y²=(x−a)(b−x)（0<a<b），支持调和均值最宽点 x*=2ab/(a+b) 标注、三角换元 Simpson 数值面积与精确解析面积 A=π(√b−√a)² 对照（相对误差 3.14e-16）以及隐式解析曲率 κ 实时计算。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（A）给出 PASS_WITH_FIXES：核心几何解析面积误差 3.14e-16、调和均值最宽点 |y'(x*)|=1.11e-10 均通过核验；指出 b<=a+0.1 钳位时未同步回写 sb.value 导致滑块位置与显示值短暂错位。
- **V3**：在 draw() 钳位分支同步更新 sb.value = b，确保滑块与数值读数完全一致。

## 权威参照（≥3）

- [MathCurve — Granville's Egg Curve (Oeuf de Granville)](https://mathcurve.com/courbes2d.gb/oeuf/oeufgranville.shtml)
- [Wolfram MathWorld — Egg Curve & Quartic Ovals](https://mathworld.wolfram.com/EggCurve.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves (Dover)](https://store.doverpublications.com/0486602885.html)
