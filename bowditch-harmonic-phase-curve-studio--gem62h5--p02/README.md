# Bowditch / Lissajous 谐波相位曲线与高精度弧长实验室

- **项目编号**：`bowditch-harmonic-phase-curve-studio--gem62h5--p02`（批次 `20261231-gem-62h5` · 槽位 `P02`）
- **分类**：A · 数学曲线、混沌动力学与交互几何工作室
- **入口文件**：`index.html`
- **探索研发**：否 ｜ **真实需求证据**：否 ｜ **独立评审数**：1

## 项目摘要

交互式研究 Bowditch（Lissajous）简谐相位曲线 x(t)=A sin(at+δ), y(t)=B sin(bt) 的频率比、相位差、对称性与周期弧长数值积分。在 N=2400 网格上交叉核验复合 Simpson 与周期梯形法弧长相对误差：3:2 (90°) 弧长 L=15.289374 (relErr=1.16e-16)，5:4 (45°) L=27.217337 (relErr=3.52e-15)，3:4 (60°) L=21.207127 (relErr=3.02e-15)。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：完整复核 3 组谐波频率比下的 Simpson 与周期梯形法弧长一致性（relErr <= 3.52e-15），确认数学公式与交互控件一致。
- **V3**：完成元数据与文档整理并通过全仓合规校验。

## 权威参照

- [Wolfram MathWorld — Lissajous Curve](https://mathworld.wolfram.com/LissajousCurve.html)
- [MacTutor History of Mathematics — Lissajous Figures](https://mathshistory.st-andrews.ac.uk/Curves/Lissajous/)
- [Trefethen, L. N. & Weideman, J. A. C. (2014) — The Exponentially Convergent Trapezoidal Rule, SIAM Review 56(3)](https://epubs.siam.org/doi/10.1137/130932132)
