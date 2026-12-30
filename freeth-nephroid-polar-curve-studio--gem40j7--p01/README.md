# Freeth's Nephroid 极坐标曲线工作室

- **项目编号**：`freeth-nephroid-polar-curve-studio--gem40j7--p01`
- **批次 / 槽位**：`20261231-gem-40j7` / `P01`
- **类别**：`A`（交互数学曲线与混沌动力学可视化）
- **入口文件**：`index.html`
- **独立评审人次**：1

## 项目简介

交互式探索 Freeth 肾形线 r(θ)=a(1+2sin(θ/2))，完整呈现 4π 周期、r_max=3a 极值点与 θ=7π/3, 11π/3 原点双重点，支持振幅 a 与扫描角 θ_max 实时调节。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 PASS（含 MINOR 建议）：确认极坐标方程、4π 周期与双重点精确；V3 按建议增加 θ_max 边界守卫，仅当扫描角覆盖 π 与 7π/3 时绘制特征点标记，Node vm.Script 语法通过。

## 权威参照

- [Wolfram MathWorld — Freeth's Nephroid](https://mathworld.wolfram.com/FreethsNephroid.html)
- [MacTutor History of Mathematics — Freeth's Nephroid](https://mathshistory.st-andrews.ac.uk/Curves/Freeths/)
- [MathCurve — Nephroid of Freeth](https://mathcurve.com/courbes2d.gb/freeth/freeth.shtml)
