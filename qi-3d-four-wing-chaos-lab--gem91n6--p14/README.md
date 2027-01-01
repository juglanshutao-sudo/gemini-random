# Qi 2005 三维立方交叉项混沌吸引子与最大李雅普诺夫指数交互实验室

- **项目编号**：`qi-3d-four-wing-chaos-lab--gem91n6--p14`（批次 `20270101-gem-91n6` · 槽位 `P14`）
- **分类**：`A` — 数学/几何/物理交互工作室
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

基于四阶 Runge-Kutta (RK4) 的 Qi (2005) 三维强非线性混沌系统（含 yz/xz/xy 交叉项）交互相空间投影与 Benettin 最大李雅普诺夫指数实验室；Python 验证器实测 c=75/80/85 对应 λ₁=+3.61387/+3.74365/+4.51627，maxR=137.725/131.905/148.059。

## 快速运行

- 入口文件：`index.html`
- 运行方式：在浏览器打开 `index.html`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审在前端 HTML 与 verify_qi.py 的 Benettin 重归一化中补充 d >= 1e-15 防除零守卫，确保任意参数下不产生 NaN。

## 权威参照（References）

- [G. Qi et al., Analysis of a New Chaotic System (Physica A, 2005)](https://www.sciencedirect.com/science/article/pii/S0378437105000439)
- [J. C. Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific, 2010)](https://sprott.physics.wisc.edu/chaos/elegant.htm)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
