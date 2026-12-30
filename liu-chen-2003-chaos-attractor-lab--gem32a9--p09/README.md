# Liu-Chen (2003) 三维二次混沌吸引子 RK4 积分与 Lyapunov 指数实验室

- **项目编号**：`liu-chen-2003-chaos-attractor-lab--gem32a9--p09`
- **所属批次**：`20261230-gem-32a9`（槽位 `P09`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

数值求解 Liu-Chen (2003) 三维二次混沌系统（dx=a*x+d*y*z, dy=b*y+e*x*z, dz=c*z+f*x*y），实时估算 Benettin 最大 Lyapunov 指数（默认参数 λ1=0.1784, max_r=26.13），并经 verify_liu_chen.py 验证 5×5 参数网格 25/25 有界。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #3 复验 verify_liu_chen.py 25/25 有界（λ1=0.1784），建议在浏览器端补齐发散/非有限值保护并跳过暂态期扰动轨道积分。
- **V3 修复复验**：V3 在 index.html 补齐 !Number.isFinite(rr)||rr>200 发散保护与暂态期跳过扰动积分优化，复验 Node vm.Script 与 verify_liu_chen.py 全通过。

## 权威参照

- [Liu, W. & Chen, G. (2003) — A New Chaotic System and Its Generation, Int. J. Bifurcation and Chaos](https://doi.org/10.1142/S0218127403006509)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Hairer, Nørsett & Wanner — Solving Ordinary Differential Equations I (RK4)](https://www.springer.com/gp/book/9783540566700)
