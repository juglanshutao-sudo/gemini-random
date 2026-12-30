# Sprott Case H (1994) 极简混沌吸引子与 Lyapunov 指数实验室

- **项目编号**：`sprott-h-1994-chaos-attractor-lab--gem35d2--p14`
- **批次与槽位**：`20261231-gem-35d2` / `P14`（类别 A：交互式几何曲线与混沌动力系统）
- **入口文件**：`index.html`
- **独立评审份数**：1
## 摘要

基于 RK4（dt=0.02, 5500 步）与 Benettin 重正化实现 Sprott Case H 极简三维混沌系统（dx=-y+z^2, dy=x+ay, dz=x-z），默认 a=0.5 处 lambda_1=0.1469、max_r=6.01，全滑块区间 [0.46, 0.52] 25/25 网格全部有界通过。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #1 独立验证全滑块范围 [0.46, 0.52] 与全偏航角画布边界及 25/25 网格有界性，判定 PASS。
- **V3**：通过 Node vm.Script 与 Python 验证器复验并完善项目文档。

## 权威参照

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2)](https://doi.org/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents, Meccanica](https://doi.org/10.1007/BF02128236)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos, CRC Press](https://doi.org/10.1201/9780429492563)
