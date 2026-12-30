# PCHIP 单调三次 Hermite 插值 vs Akima 与自然样条（15 节点）探索实验

- **项目编号**：`pchip-vs-akima-cubic-spline-interp-lab--gem45q6--p11`（Batch `20261231-gem-45q6` / `P11`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在精确 15 均匀节点同预算下，通过 12 个随机种子对比 PCHIP、Akima、自然三次样条与分段线性插值在陡峭单调跃迁与光滑振荡解析两类区间上的 L∞ 误差与单调性违背指标（0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`部分成立`（`PARTIALLY SUPPORTED`）
- **统计依据**：At exact 15-node parity on [-1,1], PCHIP achieves 0 monotonicity violation on sharp steps (vs non-zero overshoot for Cubic Spline), but on L_inf error it statistically ties Akima/Cubic Spline (winning 1/3, beating only Linear) and loses to Akima/Cubic Spline on smooth oscillatory functions (1/3).
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见新增单调性违背辅助指标（PCHIP/Akima 为 0.0 vs 自然样条 0.000661）并修正 verdict_reason 表述；L∞ 误差在陡峭跃迁区间与 Akima/自然样条统计持平（1/3，仅胜线性），光滑振荡区间劣于 Akima/自然样条（1/3），0/12 截断，结论为「部分成立」。

## 权威参考（≥3）

- [F. N. Fritsch & R. E. Carlson, Monotone Piecewise Cubic Interpolation (SIAM J. Numer. Anal., 1980)](https://epubs.siam.org/doi/10.1137/0717021)
- [H. Akima, A New Method of Interpolation and Smooth Curve Fitting Based on Local Procedures (JACM, 1970)](https://dl.acm.org/doi/10.1145/321607.321609)
- [SciPy Documentation: scipy.interpolate.PchipInterpolator](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html)
