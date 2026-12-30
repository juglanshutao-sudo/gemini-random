# 向心 Catmull-Rom 样条（α=0/0.5/1.0）防尖点与弧长重采样工作室

- **批次 / 槽位**: `20261230-g17w` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `web/index.html`
- **独立评审**: 1 独立交互与系统评审 (Interactive/Systems QA)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

交互式样条曲线几何工作室，同屏对比 Uniform（α=0）、Centripetal（α=0.5）与 Chordal（α=1.0）三种 Catmull-Rom 参数化在非均匀控制点上的尖点/自交抑制特性，并提供高精度查找表（LUT）等弧长重采样与曲率梳可视化。

## 核心机制

基于 Barry-Goldman 递推求值并引入零间距控制点退化保护（防止 coincident points 除零产生 NaN），结合分段累计弧长 LUT 二分插值实现恒速等弧长采样。

## V2–V3 实测结果与验收结论

Python 单元测试 PASS（验证重合控制点零 NaN 稳定性、端点插值精度与等弧长采样步距均匀性），前端 JS 经 node --check 语法零错误。

## V2 独立对抗评审整改摘要

- 修复相邻重合控制点导致节点区间 Δt=0 产生 NaN 的边界缺陷，在节点生成与除数中引入安全最小步长退化处理。
- 补充重合控制点与弧长重采样单调性回归测试。

## 参考项目与文献

- https://www.semanticscholar.org/paper/A-CLASS-OF-LOCAL-INTERPOLATING-SPLINES-Catmull-Rom/804c8a9a657a0b0cba2e90a6a0c5c802f91cec49
- https://people.engr.tamu.edu/schaefer/research/cr_cad.pdf
- https://en.wikipedia.org/wiki/Centripetal_Catmull%E2%80%93Rom_spline
