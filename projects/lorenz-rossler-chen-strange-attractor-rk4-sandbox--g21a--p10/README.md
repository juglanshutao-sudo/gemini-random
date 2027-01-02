# Lorenz / Rössler / Chen 三维奇异吸引子 RK4 沙盒

- **批次 / 槽位**: `20261230-g21a` / `P10`
- **分类**: `A` ｜ **探索研发**: `False` ｜ **真实需求**: `False`
- **入口**: `src/attractors.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `blocked_by_sandbox_chromium_zygote`

## 简介

基于四阶 Runge-Kutta 积分与物理时间预热 Benettin 算法，统一仿真 Lorenz、Rössler 与 Chen 三大三维混沌吸引子并估计最大李雅普诺夫指数，附带三系统切换 Canvas 前端。

## 核心机制

将 Lyapunov 预热步数改为按物理时间 transient_time / dt 动态换算，消除小步长下未入吸引子导致的估计失真。

## V2 基准与测试结果

三大系统轨迹有限且 Lyapunov 指数均为正；node --check 通过（无头 Chromium 受沙盒 zygote 限制未实拍）。

## V2 独立对抗评审整改摘要

- 物理时间动态预热与参数合法性校验。
- web/app.js 升级支持 Lorenz/Rössler/Chen 三系统切换。

## 参考项目与文献

- https://journals.ametsoc.org/view/journals/atsc/20/2/1520-0469_1963_020_0130_dnf_2_0_co_2.xml
- https://cdanfort.w3.uvm.edu/research/lorenz-1963.pdf
- https://www.worldscientific.com/doi/pdf/10.1142/S0218127499001024
- http://www.scholarpedia.org/article/Runge-Kutta_methods
