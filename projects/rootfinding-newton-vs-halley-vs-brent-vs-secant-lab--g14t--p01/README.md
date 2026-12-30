# 一维非线性求根求解器对比实验室 (Bisection vs Secant vs Brent vs Newton vs Halley)

- **批次 / 槽位**: `20261230-g14t` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现二分法、割线法、Dekker-Brent 混合法、Newton-Raphson 与三阶 Halley 求根器，在光滑超越方程、三重根 (x-1)^3、拐点陷阱 arctan(5(x-0.3)) 与非对称五次多项式 4 类典型工况下，精确核算 f/f'/f'' 函数求值次数、实证收敛阶与全局收敛率。

## 核心机制

采用分离的 xtol/ftol 与相对 ULP 缩放停机判据（防止多重根在 |f(x)|<=1e-12 时提前截断及大数根浮点精度卡死），为 6 组初值匹配 6 组变宽包围区间并按区间宽度 5% 缩放割线初始步长，同时记录分项求值数与 200x 重复微秒计时。

## V2–V3 实测结果与验收结论

单线程 6 组变宽初值（xtol=ftol=1e-12, 200x 计时重复）实测：光滑超越方程 cos(x)-x 上 Halley 实证收敛阶 p=2.99（10.0 次总求值, 1.96us）、Newton p=2.00（10.0 次, 2.02us）、Secant p=1.67（8.0 次, 2.28us）、Brent p=1.66（8.5 次, 4.89us）均大幅领先 Bisection（44.5 次）；修复三重根提前停机缺陷后，(x-1)^3 上所有超线性方法均退化为线性阶 p=1.00，Bisection（44.5 次）反超 Brent（89.0）、Secant（95.5）、Halley（121.0）与 Newton（133.0）；拐点陷阱 arctan(5(x-0.3)) 上 Newton 仅 2/6 收敛、Secant 仅 3/6 收敛，而 Bisection/Brent（9.5 次）/Halley（13.0 次）全部 6/6 收敛。

## V2 独立对抗评审整改摘要

- 分离 xtol 与 ftol 并引入相对 ULP 缩放停机判据，修复三重根在误差 ~1e-4 时提前停机及大数根 |x*|>=1e7 无法收敛的问题。
- 加固 Brent 反二次插值 fa!=fb 与割线零分母保护，修正历史轨迹为最优迭代点 b，并移除硬编码 1e12 绝对发散上限改为相对初值上限。
- 将包围法改为 6 组变宽区间匹配开区间初值不确定性，分项统计 f/f'/f'' 求值数；图表新增 Panel B IQR 误差棒与部分收敛斜线填充、Panel C 线型与 ±2% 防遮挡微偏移，经 view_file 视觉复验清晰无重叠。

## 参考项目与文献

- https://maths-people.anu.edu.au/brent/pd/rpb011a.pdf
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.root_scalar.html
- https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.root_scalar-brentq.html
- https://github.com/scipy/scipy/blob/master/scipy/optimize/_zeros_py.py
- https://en.wikipedia.org/wiki/Halley%27s_method
