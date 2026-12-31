# IFS 仿射迭代混沌游戏分形工作室 (Barnsley 蕨叶 / Sierpinski / Heighway 龙)

- **批次与槽位**: `20270101-g41b` / `P10`
- **分类**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 1. 项目概述
纯静态 HTML5 Canvas + Python NumPy 仿射迭代函数系统（IFS）混沌游戏交互工作室，内置 Barnsley 蕨叶、Sierpinski 三角与 Heighway 龙曲线预设，支持实时点数调节与自动居中缩放渲染。

## 2. 核心机制与 V2 实测结果
V2 新增 validate_rules 校验仿射矩阵谱半径 < 1（严格压缩映射）与概率非负归一，钳制 searchsorted 上界防止浮点舍入越界；Web 端补齐 devicePixelRatio 高分屏适配、单次循环极值统计（消除 Math.min(...xs) 展开栈风险）与非正方形包围盒自动居中。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/hukenovs/chaospy
- https://github.com/numpy/numpy

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent functional & code QA reviewer (R5)
- **评审与整改摘要**: R5 指出缺少仿射压缩性校验、searchsorted 上界未钳制、Canvas 缺 DPI 缩放与展开运算符风险。V2 全部修复并通过 unittest 与 node --check。
- **视觉/静态验证**: `static_js_syntax_and_python_unittest_verified_chromium_sandbox_blocked`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
