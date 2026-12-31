# Logarithmic Spiral (Spira Mirabilis) 等角螺线自相似与弧长工作室

- **项目编号**：`logarithmic-spiral-spira-mirabilis-studio--gem61g4--p02`（批次 `20261231-gem-61g4` · 槽位 `P02`）
- **分类**：A · 经典代数/超越曲线交互几何工作室
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
## 项目概述

交互式探索伯努利等角螺线 r(θ)=a·e^(bθ)（含黄金螺线 b=0.30635、鹦鹉螺 b=0.18 与快扩张预设），实时渲染切线等角 ψ=atan(1/b)，并同步交叉校验解析弧长与辛普森数值弧长、解析曲率与数值曲率。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 A 评定 PASS_WITH_FIXES：指出增长率滑块 `step=0.005` 会使黄金螺线精确值 `b=0.30635` 被 HTML 步长量化为 `0.305`，且 `exactArcLength` 在 `b=0` 处缺少除零保护。
- **V3**：将 `sb` 滑块精度调整为 `step=0.0001` 以无损承载黄金螺线 `b=0.30635`，并在 `exactArcLength` 中新增 `|b|<1e-12` 退化圆弧分支，Node VM 回归验证 `b=0` 返回精确圆弧长。

## 权威参考资料

- [MathWorld — Logarithmic Spiral](https://mathworld.wolfram.com/LogarithmicSpiral.html)
- [MacTutor History of Mathematics — Equiangular Spiral (Jacob Bernoulli)](https://mathshistory.st-andrews.ac.uk/Curves/Equiangular/)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover](https://store.doverpublications.com/0486602885.html)
