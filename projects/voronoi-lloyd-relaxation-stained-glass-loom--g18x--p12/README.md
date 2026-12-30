# Voronoi 泰森多边形与 Lloyd 松弛彩绘玻璃织机

- **槽位 / 批次**: `P12` / `20261230-g18x`
- **分类**: `B` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

交互式展示 Voronoi 泰森多边形剖分与 Lloyd 质心松弛迭代演化为均匀质心 Voronoi（CVT）彩绘玻璃纹理的过程，支持种子点数、松弛步数、铅条描边与调色方案实时调节。

## 核心机制

使用精确多边形裁剪/采样质心更新实现 Lloyd 松弛，并附 Python 核对点集能量单调下降特性做自动化验证。

## V2–V3 实测结果与验收结论

V2 单元测试与 `node --check web/app.js` 全部通过，验证 Lloyd 松弛后量化误差单调下降且所有质心保持在边界内。无头 Chromium 受沙盒 zygote 限制。

## V2 独立对抗评审整改摘要

- 加固退化空胞腔与边界质心裁剪处理，避免 NaN 漂移。
- 优化彩绘玻璃着色与铅条抗锯齿渲染参数。

## 参考项目与文献

- https://epubs.siam.org/doi/10.1137/S0036144599352836
- https://www.semanticscholar.org/paper/Least-squares-quantization-in-PCM-Lloyd/9241ea3d8cb85633d314ecb74b31567b8e73f6af
- https://en.wikipedia.org/wiki/Lloyd%27s_algorithm
- https://en.wikipedia.org/wiki/Voronoi_diagram
