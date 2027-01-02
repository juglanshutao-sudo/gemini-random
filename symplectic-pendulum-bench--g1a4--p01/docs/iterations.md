# 迭代记录（V0–V3） · symplectic-pendulum-bench--g1a4--p01

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P01`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) FSAL Velocity Verlet force caching (1 NFE/step); (2) O(dt^4) cubic Hermite Poincare crossing with interpolated px>0; (3) Added chaotic E=1/8 & near-escape E=1/6-1e-3 stress tests (T=1000); (4) Extended Double Pendulum to T=400, added Tao (2016) extended phase-space baseline & damped Newton-Raphson fallback in Implicit Midpoint — empirically demonstrating Implicit Midpoint beating RK4 at dt=0.02 (1.94x) and dt=0.04 (9.1x).
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
