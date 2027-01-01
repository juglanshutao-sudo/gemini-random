# Sundarapandian-Pehlivan 2013 三维混沌吸引子与最大李雅普诺夫指数实验室

- **项目编号**：`sundarapandian-2013-chaos-lab--gem91n6--p09`（批次 `20270101-gem-91n6` · 槽位 `P09`）
- **分类**：`A` — 数学/几何/物理交互工作室
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

基于经典四阶 Runge-Kutta (RK4) 积分的 Sundarapandian-Pehlivan 三维混沌系统交互投影与 Benettin 最大李雅普诺夫指数计算器；Python 验证脚本实测 b=35/40/45 对应 λ₁=+1.16834/+1.22696/+1.17977，maxR=64.339/71.828/77.691。

## 快速运行

- 入口文件：`index.html`
- 运行方式：在浏览器打开 `index.html`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审在前端 HTML 与 Python 验证器的 Benettin 重归一化步骤均增加 d >= 1e-15 下界保护，防止极端参数下除零或 log(0) 导致 NaN。

## 权威参照（References）

- [S. Vaidyanathan & I. Pehlivan, Analysis, Control and Synchronization of a New 3D Chaotic System (2012/2013)](https://www.sciencedirect.com/science/article/pii/S089571771200043X)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos (2nd ed., CRC Press)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
