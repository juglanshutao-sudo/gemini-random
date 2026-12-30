# 数值插值稳定性与单调性对比实验室 (Lagrange vs Chebyshev vs Cubic Spline vs PCHIP)

- **批次 / 槽位**: `20261230-g15u` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现等距拉格朗日重心插值、二类切比雪夫重心插值、O(n) 追赶法（Thomas）非扭结三次样条与 Fritsch-Carlson 单调保形 PCHIP，在 Runge 函数、非光滑 |x| 尖点、陡峭 Sigmoid 与光滑解析函数 exp(sin 3x) 四类工况下系统对比 L_inf 误差、单调过冲与单线程求值耗时。

## 核心机制

采用真实对数尺度重心权重消除窄区间下溢，使用 O(n) 追赶法替代 O(n^3) 稠密求解器构建三次样条，节点预计算移出计时区并以 25 次乱序重复记录中位数与 IQR。

## V2–V3 实测结果与验收结论

单线程 25x 乱序重复（N=8..48, 501 评估点）实测：Runge 工况 N=48 上等距 Lagrange 发散至 L_inf=3.05e5，而 Chebyshev Barycentric 降至 1.73e-4、Cubic Spline (NaK) 降至 1.80e-4；Smooth exp(sin 3x) N=48 上 Chebyshev Barycentric 达到机器精度 1.33e-15（全精度浮点落盘），远超三次样条（3.79e-5）与 PCHIP（2.83e-3）；Sharp Sigmoid 上 PCHIP 全程保持严格零过冲（0.0）；O(n) Thomas 三次样条（0.155ms）与 PCHIP（0.122ms）求值速度较重心公式（0.385–0.424ms）快 2.5–3.5x。

## V2 独立对抗评审整改摘要

- 将 barycentric_weights_general 改写为真对数和+符号积并加入重复节点校验，消除窄区间下溢风险。
- 将 cubic_spline_not_a_knot 从 O(n^3) 稠密求解器重构为真 O(n) Thomas 追赶法，并补齐 n=1/2/3 边界保护。
- 将节点预计算移出计时区，JSON 保留 15 位科学计数法消除 1e-15 被截断为 0.0 的失真，升级为 4 联图（新增单线程耗时中位数+IQR 面板及显式 1e-15/1e-8 截断底线）并经 view_file 实图复验。

## 参考项目与文献

- https://epubs.siam.org/doi/10.1137/S0036144502417715
- https://people.maths.ox.ac.uk/trefethen/barycentric.pdf
- https://epubs.siam.org/doi/10.1137/0717021
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.CubicSpline.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.BarycentricInterpolator.html
