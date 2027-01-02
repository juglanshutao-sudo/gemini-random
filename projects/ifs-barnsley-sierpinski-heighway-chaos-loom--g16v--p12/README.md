# IFS 迭代函数系统分形混沌织布机 (Barnsley Fern / Sierpinski / Heighway Dragon)

- **批次 / 槽位**: `20261230-g16v` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive & Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

基于 ImageData 像素缓冲加速的浏览器 IFS 混沌游戏生成艺术工作室与 Python 盒计数分形维数估计器，内置 Barnsley 蕨叶、Sierpinski 三角形与 Heighway 龙曲线三类经典吸引子并实时计算盒计数维数。

## 核心机制

前端通过离屏 ImageData 像素数组批量写入与 requestAnimationFrame 节流消除 12 万点 fillRect 卡顿，Python/JS 对齐精确仿射变换权重与高度常数。

## V2–V3 实测结果与验收结论

Python 单元测试 2/2 通过（Sierpinski 盒计数维数实测贴近 log(3)/log(2)≈1.585，种子确定性及非法输入校验通过），index.html 通过 node --check。

## V2 独立对抗评审整改摘要

- 前端从 120k 次同步 fillRect 升级为 ImageData 直接像素写入 + rAF 节流，新增 Reseed 按钮与实时盒计数维数 HUD。
- 对齐前端与 Python 的 Sierpinski 权重（1/3）和高度（0.4330127），并在 Python 补充 n_points<=0 与空点集校验。

## 参考项目与文献

- https://maths-people.anu.edu.au/~john/Assets/Research%20Papers/fractals_self-similarity.pdf
- https://mate.dm.uba.ar/~umolter/materias/referencias/B.pdf
- https://en.wikipedia.org/wiki/Barnsley_fern
- https://en.wikipedia.org/wiki/Dragon_curve
- https://en.wikipedia.org/wiki/Box_counting
