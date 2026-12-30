# TSUCS1 三scroll 统一混沌吸引子 RK4 积分与 Benettin Lyapunov 实验室

- **项目编号**：`tsucs1-chen-chaos-attractor-lab--gem32a9--p14`
- **所属批次**：`20261230-gem-32a9`（槽位 `P14`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

数值模拟 Lü-Chen (2006) TSUCS1 混沌系统（dx=a(y-x)+d*x*z, dy=f*y-x*z, dz=c*z+x*y-e*x^2），支持双参数交互调节与 Benettin 最大 Lyapunov 指数估算（默认 λ1=0.3226, max_r=96.85），经 verify_tsucs1.py 证明 5×5 参数网格 25/25 有界。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #3 复验 verify_tsucs1.py 25/25 有界（λ1=0.3226），建议在浏览器端补齐发散/非有限值保护并跳过暂态期扰动轨道积分。
- **V3 修复复验**：V3 在 index.html 补齐 !Number.isFinite(rr)||rr>500 发散保护与暂态期跳过扰动积分优化，复验 Node vm.Script 与 verify_tsucs1.py 全通过。

## 权威参照

- [Lü, J. & Chen, G. (2006) — Generating Multiscroll Chaotic Attractors, Int. J. Bifurcation and Chaos](https://doi.org/10.1142/S0218127406015179)
- [Pan, L. et al. (2010) — Analysis of Three-Scroll Unified Chaotic System (TSUCS1)](https://doi.org/10.1016/j.cnsns.2009.11.019)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents](https://doi.org/10.1007/BF02128236)
