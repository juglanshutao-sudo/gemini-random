# 行进正方形与融合球等值线工作室 (Marching Squares & Metaballs Isocontour Studio)

- **批次 / 槽位**: `20261230-g15u` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive / Physics / Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

单文件浏览器实时融合球（Metaballs）等值线渲染器与 Python Marching Squares 几何提取内核，实现 16 态查表线性插值与渐近判定器（Asymptotic Decider）鞍点拓扑消歧。

## 核心机制

采用 Nielson-Hamann 渐近判定器公式 (v0*v2-v1*v3)/((v0+v2)-(v1+v3)) 精确区分 Case 5 与 Case 10 鞍点连通/分离拓扑，前端采用独立 DPR resize 监听与等比世界坐标投影。

## V2–V3 实测结果与验收结论

通过单球闭合等值线半径精度检验、Case 5 与 Case 10 在阈值跨过鞍点值时的精确拓扑翻转单测、网格形状校验单测及前端 JS 语法验证。

## V2 独立对抗评审整改摘要

- 修复 index.html 在 requestAnimationFrame 每帧重置 canvas.width/height 导致 60fps 显存重分配及宽屏椭圆拉伸问题，改为 resize 事件 + devicePixelRatio + 等比缩放。
- 在 Python extract_isocontours 增加 field.shape 与 (len(ys), len(xs)) 严格维度校验，并补全 Case 5/10 拓扑翻转端点断言测试。

## 参考项目与文献

- https://jamie-wong.com/2014/08/19/metaballs-and-marching-squares/
- https://graphics.stanford.edu/courses/cs164-10-spring/Handouts/paper_p83-nielson.pdf
- https://cgl.ethz.ch/teaching/scivis_common/Literature/Newman06.pdf
- https://en.wikipedia.org/wiki/Marching_squares
