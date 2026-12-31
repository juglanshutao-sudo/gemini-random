# 元球标量场与 Marching Squares 等值线工作室

- **批次与槽位**: `20270101-g41b` / `P12`
- **分类**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 1. 项目概述
实时动态元球（Metaballs）标量场与线性插值 Marching Squares 等值线提取工作室，支持等值阈值滑块、动画暂停/播放控制与精确鞍点拓扑消歧。

## 2. 核心机制与 V2 实测结果
V2 在 Python 与 Web 两端同步修复 P1 级 Marching Squares 鞍点歧义（Case 5 与 Case 10 均通过单元中心双线性均值 0.25*(v00+v10+v11+v01) 与阈值比较决定对角连通或分离），修复 Web 端插值除零隐患，新增输入形状校验、rafId 暂停/卸载清理与 HiDPI 适配。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/pmiloslavsky/strange_attractor_visualizer

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent functional & code QA reviewer (R5)
- **评审与整改摘要**: R5 发现 Case 5/10 鞍点无条件配对拓扑错误、Web 插值 b-a===-1e-9 除零风险、缺少形状校验与动画清理。V2 全部修复并新增鞍点正反双测。
- **视觉/静态验证**: `static_js_syntax_and_python_unittest_verified_chromium_sandbox_blocked`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
