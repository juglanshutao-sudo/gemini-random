# 平面三体辛积分编舞沙盒 (Yoshida 4th-Order vs RK4 能量与角动量守恒)

- **槽位 / 批次**: `P10` / `20261230-g19y`
- **分类**: `A` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

交互式平面三体编舞（Chenciner-Montgomery 8 字轨道等）物理沙盒与 Python 数值核，对比 4 阶 Yoshida 辛积分器与经典 4 阶 Runge-Kutta（RK4）在长时积分中的总能量漂移 |ΔE| 与总角动量守恒 |ΔL_z|。

## 核心机制

采用 Yoshida 4 阶对称辛分裂系数（w₁, w₀）推进哈密顿系统，并在 Python 核与前端 Canvas 实时追踪机械能与角动量 L_z 误差曲线。

## V2–V3 实测结果与验收结论

V2 补齐经典 RK4 对照积分器与总角动量 L_z 守恒量计算，Python 核心单测全通（Yoshida 4 阶在 8 字编舞轨道上能量与角动量漂移均保持极低有界），前端 JS 通过 `node --check`（无头 Chromium 受沙盒 seccomp/zygote 限制未执行渲染截图）。

## V2 独立对抗评审整改摘要

- 新增经典 RK4 积分器对照与总角动量 L_z 计算接口，便于直接量化辛方法与非辛方法长期漂移差异。
- 校验 8 字编舞轨道初值与质量非负边界检查。

## 参考项目与文献

- https://arxiv.org/abs/math/0011268
- http://eudml.org/doc/121861
- https://www.semanticscholar.org/paper/Construction-of-higher-order-symplectic-integrators-Yoshida/2530b0f646813c87fd318d5831505c1676ded35c
- http://www.scholarpedia.org/article/N-body_choreographies
