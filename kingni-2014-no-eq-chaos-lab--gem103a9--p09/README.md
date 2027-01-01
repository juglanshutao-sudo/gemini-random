# Kingni (2014) 无平衡点隐藏吸引子三维混沌系统仿真实验室

- **项目编号**：`kingni-2014-no-eq-chaos-lab--gem103a9--p09`
- **所属批次**：`20270102-gem-103a9`（槽位 `P09`）
- **分类**：A（视觉艺术与物理数学仿真）
- **入口文件**：`index.html`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1

## 项目简介

基于 Kingni 等人 (2014) 无平衡点三维自治混沌系统（ẋ = −y, ẏ = x + z, ż = 2y² + xz − a）的交互式 RK4 轨迹与最大 Lyapunov 指数实验室，附带 verify_kingni.py 验证 a=1.15/1.25/1.35 三组参数均呈正最大 Lyapunov 指数（λ₁ = +0.07277 / +0.05813 / +0.05184）且有界（maxR = 17.597 / 12.509 / 10.305）。

## V3 评审修复与复验

独立评审（Reviewer-A）核验无平衡点解析证明、RK4 与 Benettin 切向量重正化及三参数扫描结果完全一致（PASS），冻结 V3。

## 权威参照（≥3）

- [Kingni, S. T. et al. (2014): Three-dimensional chaotic autonomous system with only one stable equilibrium or no equilibrium (EPJ Plus)](https://doi.org/10.1140/epjp/i2014-14135-x)
- [Jafari, S., Sprott, J. C. & Hashemi Golpayegani (2013): Elementary quadratic chaotic flows with no equilibria (Physics Letters A)](https://doi.org/10.1016/j.physleta.2013.01.009)
- [Benettin, G. et al. (1980): Lyapunov characteristic exponents for smooth dynamical systems (Meccanica)](https://doi.org/10.1007/BF02128236)
