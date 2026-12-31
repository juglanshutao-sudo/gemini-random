# Catenoid–Helicoid 极小曲面 Bonnet 等距变形交互工作室

- **批次与槽位**：`20270101-gem-76y1` / `P02`
- **类别**：A（交互几何与数学可视化）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

实现悬链面与螺旋面之间的 Bonnet 伴随极小曲面族等距变形（X_φ(u,v) = cos φ·Catenoid + sin φ·Helicoid），实时检验第一基本形式 E = G = cosh²(u/c), F = 0 与高斯曲率 K(u) = -1/(c² cosh⁴(u/c)) 全程不变。

## 验证与复验结果

V3 修复后 Node VM 复验通过：φ=0° 精确还原悬链面、φ=90° 精确还原螺旋面，且 φ∈{0°,45°,90°} 下 E=G=cosh²(u/c)、F=0（误差 < 1e-6）。

## V3 独立评审修复记录

响应独立评审 NEEDS_FIX：交换 bonnetPt() 中的 cos(φ) 与 sin(φ) 权重，使 φ=0° 对应悬链面、φ=90° 对应螺旋面，与界面预设按钮与公式副标题完全一致并经 Node VM 复验通过。

## 权威参照（≥3）

- [Catenoid–Helicoid Associate Family — Wolfram MathWorld](https://mathworld.wolfram.com/Helicoid.html)
- [do Carmo, M. P. (1976) Differential Geometry of Curves and Surfaces, Prentice-Hall](https://www.pearson.com/en-us/subject-catalog/p/differential-geometry-of-curves-and-surfaces/P200000006307)
- [Minimal Surfaces & Bonnet Transformation — Keenan Crane (CMU DDG)](https://www.cs.cmu.edu/~kmcrane/Projects/DDG/)
