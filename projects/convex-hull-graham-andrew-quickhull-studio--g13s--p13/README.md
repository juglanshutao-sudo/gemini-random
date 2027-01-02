# 二维凸包多算法对比与旋转卡壳几何工作室

- **批次 / 槽位**: `20261230-g13s` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

集 Graham Scan、Andrew 单调链、Jarvis March 与 Quickhull 四种经典二维凸包算法及 Toussaint 旋转卡壳（Rotating Calipers）直径计算于一体的交互几何工作室。

## 核心机制

统一严格逆时针（CCW）顶点序与共线点消除约定，实现 $O(h)$ 旋转卡壳线性求最远点对（凸包直径），并在前端支持 4 种算法实时切换、单步回放与直径连线高亮。

## V2–V3 实测结果与验收结论

全部 V2 几何一致性单元测试 PASS：在随机点集、全共线点、重复点与圆周退化点集上，Graham/Andrew/Jarvis/Quickhull 四算法输出严格一致的 CCW 凸包顶点，旋转卡壳直径与 $O(n^2)$ 暴力最远点对误差 < 1e-12（浏览器截图受容器 zygote 限制如实标记）。

## V2 独立对抗评审整改摘要

- 修复 Quickhull 顶点朝向一致性，确保与 Graham/Andrew/Jarvis 严格输出同序 CCW 凸包。
- 新增 Toussaint 旋转卡壳 `rotating_calipers_diameter` 并在前端 UI 加入 4 算法下拉切换器与直径高亮显示。

## 参考项目与文献

- https://www.semanticscholar.org/paper/Another-Efficient-Algorithm-for-Convex-Hulls-in-Two-Andrew/5515264e5978cc685ddc4e8e88df56901a396c66
- https://www.cise.ufl.edu/~ungor/courses/fall06/papers/QuickHull.pdf
- https://web.cs.swarthmore.edu/~adanner/cs97/s08/pdf/calipers.pdf
- https://cp-algorithms.com/geometry/convex-hull.html
- https://doc.cgal.org/Manual/3.1/doc_html/cgal_manual/Convex_hull_2/Chapter_main.html
