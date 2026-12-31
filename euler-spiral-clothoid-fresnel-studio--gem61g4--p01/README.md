# Euler Spiral (Clothoid) 菲涅耳积分与线性曲率交互工作室

- **项目编号**：`euler-spiral-clothoid-fresnel-studio--gem61g4--p01`（批次 `20261231-gem-61g4` · 槽位 `P01`）
- **分类**：A · 经典代数/超越曲线交互几何工作室
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
## 项目概述

交互式探索欧拉螺线（回旋曲线 / Cornu Spiral）C(s)=∫cos(πt²/2)dt、S(s)=∫sin(πt²/2)dt，标注渐近焦点 (±0.5, ±0.5)，并通过局部增量辛普森积分与幂级数交叉验证线性曲率律 κ(s)=πs（全范围曲率偏差 < 1e-7）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 A 评定 PASS_WITH_FIXES：指出原 `numericCurvature` 在 s±h 处因复合辛普森步数跳变引起约 1e-4 级曲率噪声；建议固定积分网格并同步 s₀ 滑块上下界、显式标注 |s₀|>1.2 时的级数验证钳位区间及修正注释。
- **V3**：引入 `fresnelDelta(a, b)` 对 `[s-h, s]` 与 `[s, s+h]` 直接做局部辛普森积分（`h=1e-5`）彻底消除 `[0, s]` 抵消误差，经 Node VM 回归核验 `s₀∈[-2.4, 2.4]` 曲率误差全部 `< 1e-7`；同步 `ss0` 范围与 `s_max` 并标注级数钳位区间。

## 权威参考资料

- [NIST Digital Library of Mathematical Functions (DLMF) — §7.2 Fresnel Integrals](https://dlmf.nist.gov/7.2)
- [MathWorld — Cornu Spiral (Euler Spiral / Clothoid)](https://mathworld.wolfram.com/CornuSpiral.html)
- [Levien, R. (2008) — The Euler Spiral: A Mathematical History, UC Berkeley Tech Report](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-111.html)
