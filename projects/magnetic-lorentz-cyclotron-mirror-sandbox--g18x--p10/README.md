# 洛伦兹力与磁镜约束带电粒子 Boris 辛推演沙盒

- **槽位 / 批次**: `P10` / `20261230-g18x`
- **分类**: `A` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

基于保能量 Boris 辛推演器（leapfrog 半步初始化）构建带电粒子在均匀磁场回旋、E×B 漂移与轴对称磁镜（Magnetic Mirror）中的实时交互沙盒，附 Python 数值核与能量守恒测试。

## 核心机制

采用标准 Boris 速度半步回拉初始化（-dt/2），在纯磁场下保持机器精度动能守恒（|ΔKE| < 1e-12）与稳定拉莫尔回旋半径。

## V2–V3 实测结果与验收结论

V2 整改与单元测试通过（test_boris_pusher.py OK，|Δr| < 0.05，|ΔKE| < 1e-12），`node --check web/app.js` 通过。注：修复了测试初速度方向笔误（[0, -1, 0] 绕原点回旋）。无头 Chromium 受沙盒 zygote 限制未执行浏览器截图。

## V2 独立对抗评审整改摘要

- 在 Boris 模拟入口补齐 -dt/2 半步初始化与 dt/steps 有限性边界校验。
- 修正单元测试中纯磁场圆轨道初速度方向使回旋中心严格对齐原点 (0,0,0)。

## 参考项目与文献

- https://pubs.aip.org/aip/pop/article-abstract/20/8/084503/317652
- https://en.wikipedia.org/wiki/Lorentz_force
- https://en.wikipedia.org/wiki/Magnetic_mirror
- https://en.wikipedia.org/wiki/Particle-in-cell
