# B 样条 O(p²) de Boor 递推求值与节点向量交互设计工作室

- **批次 / 槽位**: `20261230-g16v` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive & Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

同时实现 O(p²) 迭代 de Boor 曲线求值算法与递归 Cox-de Boor 基函数对拍验证的交互式 B 样条设计工具，支持 1–5 阶动态切换、鼠标/触控拖拽控制点、双击增点与响应式归一化画布。

## 核心机制

Python 与前端 JS 均升级为真正的 O(p²) 迭代 de Boor 算法，与 Cox-de Boor 基函数加权和保持 <1e-9 数值等价，控制点采用归一化坐标确保任意屏宽无裁剪。

## V2–V3 实测结果与验收结论

Python 单元测试 2/2 通过（验证单位分解、端点插值、de Boor 与 Cox-de Boor 1e-9 精度对拍及非法节点向量拒检），index.html 通过 node --check。

## V2 独立对抗评审整改摘要

- 在 Python 与 JS 中均补齐真正的 O(p²) 迭代 de Boor 求值器（de_boor_eval_point / deBoor），消除高阶 O(2^p) 递归开销与文档名实不符。
- 前端控制点改用归一化比例坐标防窄屏裁剪，迁移至 Pointer Events 兼容触控并新增 Reset Control Points 按钮；后端增加自定义 knots 长度与单调性校验。

## 参考项目与文献

- https://www.semanticscholar.org/paper/4c922be8a3e4384eb6ed3bbe061df00759dfe4d2
- https://archive.org/details/practicalguideto0027debo
- https://cse.usf.edu/~lespiegl/nurbs.htm
- https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/B-spline/bspline-curve-prop.html
