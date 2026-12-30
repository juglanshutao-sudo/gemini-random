# 有理 Bézier 圆锥曲线与 NURBS 齐次坐标工作室

- **槽位 / 批次**: `P13` / `20261230-g19y`
- **分类**: `D` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

基于齐次坐标 de Casteljau 与 Cox-de Boor 递推的有理 Bézier/NURBS 曲线交互工作室，支持实时调节控制点权重 w 精确构造圆弧、椭圆、抛物线与双曲线并自动分类圆锥曲线类型。

## 核心机制

将 2D 权重控制点提升至 3D 齐次空间 (wᵢxᵢ, wᵢyᵢ, wᵢ) 做仿射不变求值后再投影回欧氏平面；依据不变量 ρ = w₁²/(w₀w₂) 判定椭圆/抛物线/双曲线。

## V2–V3 实测结果与验收结论

V2 修复非正权/NaN 输入与零分母边界保护并新增标准二次有理圆锥曲线分类器，Python 核心单测验证四分之一圆弧半径误差 <1e-12，前端 JS 通过 `node --check`。

## V2 独立对抗评审整改摘要

- 增加 NaN/非正权重与节点向量单调性校验，消除退化除零风险。
- 补齐圆锥曲线类型不变量分类器（ellipse / parabola / hyperbola）及精确圆弧单测。

## 参考项目与文献

- http://home.zcu.cz/~bastl/GM1/the-nurbs-book.pdf
- https://shop.elsevier.com/books/curves-and-surfaces-for-cagd/farin/978-0-08-095949-8
- https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/NURBS/RB-conics.html
- https://pomax.github.io/bezierinfo/
