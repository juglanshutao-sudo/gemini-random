# Chirikov-Taylor 标准映射保面积辛动力学与 KAM 环面破裂实验室

- **项目编号**：`P09` (`chirikov-standard-map-chaos-lab--gem66n9--p09`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：E · 混沌动力系统与离散映射分析
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

Chirikov-Taylor 标准映射（p_{n+1}=p_n+K sin θ_n, θ_{n+1}=θ_n+p_{n+1} mod 2π）相空间交互实验室，实时观察 Greene 临界值 K_c≈0.971635 前后 KAM 不变环面破裂与全局混沌海涌现，附 verify_chirikov.py 显式 2×2 雅可比行列式保面积校验（|det(J)-1|<=4.44e-16）与最大 Lyapunov 指数计算。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR_FIXES：核验切空间更新与 Lyapunov 指数结果精确，建议 verify_chirikov.py 显式构造 2×2 雅可比矩阵元素计算 ad-bc 校验 det(J)=1。
- **V3**：已将 verify_chirikov.py 更新为显式 2×2 雅可比矩阵 det(J)=j00*j11-j01*j10 校验，复跑确认 K∈{0.5, 0.971635, 2.0, 5.0} 均满足 max|det(J)-1|<=4.44e-16。

## 权威参照（≥3）

- [Chirikov, B. V. (1979) — A Universal Instability of Many-Dimensional Oscillator Systems, Physics Reports 52(5), 263–379](https://doi.org/10.1016/0370-1573(79)90023-1)
- [Greene, J. M. (1979) — A Method for Determining a Stochastic Transition, J. Math. Phys. 20(6), 1183–1201](https://doi.org/10.1063/1.524170)
- [Scholarpedia — Chirikov Standard Map](http://www.scholarpedia.org/article/Chirikov_standard_map)
