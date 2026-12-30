# 阿波罗尼奥斯垫圈复笛卡尔圆定理织机 (Apollonian Gasket Descartes Circle Loom)

- **批次 / 槽位**: `20261230-g15u` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive / Physics / Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

基于复笛卡尔圆定理（Complex Descartes Circle Theorem）的阿波罗尼奥斯分形垫圈交互生成织机，支持曲率上限滑块、多主题色板切换与精确切点递归填充。

## 核心机制

同时求解实曲率公式与复圆心公式的两个分支，保留所有满足相切残差容差的不同根并采用空间容差去重，完整生成上下镜像对称的无重叠分形圆簇。

## V2–V3 实测结果与验收结论

通过全部几何单测（descartes_circles 同时返回 +2/3i 与 -2/3i 双对称根、generate_gasket(max_k=40) 上下半平面圆数完全镜像相等且全部正曲率圆两两零重叠）及前端 JS 语法验证。

## V2 独立对抗评审整改摘要

- 修复独立评审发现的 CRITICAL 算法缺陷：Python descartes_circles 与前端 index.html soddy() 原先对同一曲率 k4 仅保留单一 best 根，导致 (-1,2,2) 丢失整个下半对称分形；现保留全部残差合格的去重根。
- 将易边界碰撞的字符串/四舍五入去重替换为基于 |k_a-k_b| 与 |z_a-z_b| 的空间容差去重，并新增镜像对称性与零重叠几何单测。

## 参考项目与文献

- https://arxiv.org/abs/math/0101066
- https://websites.umich.edu/~lagarias/doc/descartes.pdf
- https://paulbourke.net/fractals/apollony/
- https://paulbourke.net/papers/apollony/apollony.pdf
