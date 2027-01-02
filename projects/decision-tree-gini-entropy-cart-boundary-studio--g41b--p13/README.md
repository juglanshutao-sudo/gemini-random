# CART 决策树 Gini/Entropy 交互决策边界工作室

- **批次与槽位**: `20270101-g41b` / `P13`
- **分类**: `D` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 1. 项目概述
交互式二维 CART 决策树分类边界可视化与 Python 引擎，支持最大深度调节、Gini/Entropy 准则切换，并支持在画布上点击新增任意类别样本点实时重训决策树。

## 2. 核心机制与 V2 实测结果
V2 修复 P1 级 NaN/Inf 未校验与 predict 1D/特征数不匹配崩溃问题，消除纯节点熵值 -1.6e-15 负零误差（严格过滤 probs>0），Web 端补齐点击添点、类别选择、重置按钮与 HiDPI 缩放。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/JustGlowing/minisom/

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent functional & code QA reviewer (R5)
- **评审与整改摘要**: R5 发现 NaN 静默右偏、predict 缺维度校验、纯节点负熵及 Web 端缺少交互点选。V2 全部修复并补齐单测。
- **视觉/静态验证**: `static_js_syntax_and_python_unittest_verified_chromium_sandbox_blocked`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
