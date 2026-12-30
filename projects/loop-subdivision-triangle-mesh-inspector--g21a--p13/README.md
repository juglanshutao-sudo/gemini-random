# Loop 三角网格细分曲面检查器

- **批次 / 槽位**: `20261230-g21a` / `P13`
- **分类**: `D` ｜ **探索研发**: `False` ｜ **真实需求**: `False`
- **入口**: `src/loop_subdiv.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `blocked_by_sandbox_chromium_zygote`

## 简介

实现 Charles Loop (1987) 内部边/边界边/顶点平滑细分规则，支持流行性检测、引用顶点欧拉示性数 χ 验证与 3D 线框旋转投影 Canvas。

## 核心机制

拒绝共享 >2 个面的非流行边与异常边界顶点，默认忽略孤立顶点计算欧拉示性数 χ，并替换矩形占位为真实八面体线框投影。

## V2 基准与测试结果

八面体细分后面数 8→32 且保持 χ=2，成功拒绝非流行边并忽略孤立顶点；node --check 通过。

## V2 独立对抗评审整改摘要

- 增加非流行边与边界度异常拒收及孤立顶点过滤。
- web/app.js 替换为真实 3D 八面体旋转线框投影渲染。

## 参考项目与文献

- https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/thesis-10.pdf
- https://www.microsoft.com/en-us/research/publication/smooth-subdivision-surfaces-based-on-triangles/
- https://www.opensubdiv.org/
- https://www.semanticscholar.org/paper/Evaluation-of-Loop-Subdivision-Surfaces-Stam/50da9a8f3c23e5c5c049ee39faee90240fe84700
