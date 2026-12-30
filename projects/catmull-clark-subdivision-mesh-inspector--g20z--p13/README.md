# Catmull-Clark 细分曲面引擎与 3D 线框拓扑检视器

- **槽位 / 批次**: `P13` / `20261230-g20z`
- **分类**: `D` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

实现支持任意闭合流形与开放边界多边形网格的精确 Catmull-Clark 细分曲面引擎（Python）及交互式 3D 透视投影线框检视器（Web），自动验证欧拉示性数 χ=V−E+F 拓扑不变量。

## 核心机制

严格计算面点、边点与旧顶点更新，在 V2 中补齐开放网格边界顶点规则（1/8·prev + 6/8·P + 1/8·next）以及面去重、越界、孤立顶点与非流形边（>2 邻面）完整校验。

## V2–V3 实测结果与验收结论

V2 单元测试与 node --check 全通：立方体连续 3 阶细分面数精确为 24→96→384 且 χ≡2；正八面体 8 三角面一步细分为 24 四边形且 χ=2；开放平面单四边形一步细分为 4 四边形且 χ=1、保持 z=0 共面；退化面安全抛出 ValueError。

## V2 独立对抗评审整改摘要

- 实现开放网格边界顶点 Catmull-Clark 更新规则（1/8, 6/8, 1/8）与非流形边/孤立顶点/退化面校验。
- 补齐开放四边形与正八面体三角网格细分拓扑单元测试。

## 参考项目与文献

- https://www.semanticscholar.org/paper/Recursively-generated-B-spline-surfaces-on-meshes-Catmull-Clark/bf4637ae5bdd7f148d0138b8d37ffa58289b8cd6
- https://www.dgp.toronto.edu/public_user/stam/reality/Research/pdf/sig98.pdf
- https://www.opensubdiv.org/
- https://github.com/pixaranimationstudios/opensubdiv
