# Sprott Case G (1994) 极简混沌吸引子与 Lyapunov 指数实验室

- **项目编号**：`sprott-g-1994-chaos-attractor-lab--gem35d2--p09`
- **批次与槽位**：`20261231-gem-35d2` / `P09`（类别 A：交互式几何曲线与混沌动力系统）
- **入口文件**：`index.html`
- **独立评审份数**：1
## 摘要

基于 RK4（dt=0.02, 5500 步）与 Benettin 重正化算法实现 Sprott Case G 极简三维混沌系统（dx=ax+z, dy=xz-y, dz=-x+y），默认 a=0.4 处 lambda_1=0.0558、max_r=3.72，25/25 网格全部有界通过。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #1 检出 1 个 MAJOR（HTML 滑块上限 a=0.46 越界发散，且验证器网格未覆盖两端点）。
- **V3**：将 HTML 滑块收紧至已验证有界区间 [0.34, 0.44] 并扩展 verify_sprott_g.py 网格至精确端点 (0.34..0.44)，复验 25/25 VERIFIED 与 Node vm.Script 通过。

## 权威参照

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2)](https://doi.org/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents, Meccanica](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://doi.org/10.1142/7183)
