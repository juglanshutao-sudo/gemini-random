# Brusselator Hopf-Turing 反应扩散织机

- **批次 / 槽位**: `20261230-g21a` / `P12`
- **分类**: `B` ｜ **探索研发**: `False` ｜ **真实需求**: `False`
- **入口**: `src/brusselator.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `blocked_by_sandbox_chromium_zygote`

## 简介

二维周期边界 Brusselator 反应扩散仿真器，包含解析 Hopf / Turing 失稳阈值、线性色散增长率 Re(λ(k²))、CFL 数值稳定性防护与真实 2D Canvas 反应扩散前端。

## 核心机制

严格校验 du < dv 物理 Turing 条件与 dt <= dx²/(4 max(du,dv)) 扩散 CFL 界，并替换 V1 占位条纹为真实二维演化。

## V2 基准与测试结果

通过阈值、正色散增长率、CFL 越界拒收与二维有限演化单测；node --check 通过。

## V2 独立对抗评审整改摘要

- 增加正参数、du < dv 与扩散 CFL 显式校验及 dispersion_growth_rate。
- 替换占位条纹为真实 48×48 周期边界 Brusselator 演化绘制。

## 参考项目与文献

- https://pubs.aip.org/aip/jcp/article/48/4/1695/83930/Symmetry-Breaking-Instabilities-in-Dissipative
- https://royalsocietypublishing.org/rstb/article/237/641/37/112910/The-chemical-basis-of-morphogenesis
- http://www.scholarpedia.org/article/Andronov-Hopf_bifurcation
- https://en.wikipedia.org/wiki/Brusselator
