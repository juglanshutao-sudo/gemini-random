# Review & Remediation Log — P01 (interp-lagrange-vs-chebyshev-vs-cubic-spline-vs-barycentric-lab--g15u--p01)

- **Batch**: `20261230-g15u`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将 barycentric_weights_general 改写为真对数和+符号积并加入重复节点校验，消除窄区间下溢风险。
- 将 cubic_spline_not_a_knot 从 O(n^3) 稠密求解器重构为真 O(n) Thomas 追赶法，并补齐 n=1/2/3 边界保护。
- 将节点预计算移出计时区，JSON 保留 15 位科学计数法消除 1e-15 被截断为 0.0 的失真，升级为 4 联图（新增单线程耗时中位数+IQR 面板及显式 1e-15/1e-8 截断底线）并经 view_file 实图复验。

## Post-Remediation Verification

单线程 25x 乱序重复（N=8..48, 501 评估点）实测：Runge 工况 N=48 上等距 Lagrange 发散至 L_inf=3.05e5，而 Chebyshev Barycentric 降至 1.73e-4、Cubic Spline (NaK) 降至 1.80e-4；Smooth exp(sin 3x) N=48 上 Chebyshev Barycentric 达到机器精度 1.33e-15（全精度浮点落盘），远超三次样条（3.79e-5）与 PCHIP（2.83e-3）；Sharp Sigmoid 上 PCHIP 全程保持严格零过冲（0.0）；O(n) Thomas 三次样条（0.155ms）与 PCHIP（0.122ms）求值速度较重心公式（0.385–0.424ms）快 2.5–3.5x。
