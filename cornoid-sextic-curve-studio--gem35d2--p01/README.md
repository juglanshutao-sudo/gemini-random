# 角状六次曲线（Cornoid Sextic）解析面积与曲率工作室

- **项目编号**：`cornoid-sextic-curve-studio--gem35d2--p01`
- **批次与槽位**：`20261231-gem-35d2` / `P01`（类别 A：交互式几何曲线与混沌动力系统）
- **入口文件**：`index.html`
- **独立评审份数**：1
## 摘要

交互式绘制角状六次参数曲线 x=a cos(t)cos(2t), y=a sin(t)(1+2cos^2(t))，实时计算格林公式解析面积 3/2 pi a^2 与 Simpson 数值积分（N=400，误差 <=4.44e-15）及动态曲率。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #1 独立验证参数方程、解析导数（精度 1e-9）、解析面积与 Simpson 积分一致（<=4.44e-15）及最大缩放画布边界，判定 PASS。
- **V3**：保持完整实现并通过 Node vm.Script 语法校验，记录窄屏纵横比与二阶中心差分细节说明。

## 权威参照

- [MathCurve — Cornoid (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/cornoide/cornoide.shtml)
- [Wolfram MathWorld — Cornoid](https://mathworld.wolfram.com/Cornoid.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover](https://store.doverpublications.com/0486602885.html)
