# 阿贝尔沙堆自组织临界雪崩工作室 (Bak-Tang-Wiesenfeld Sandpile)

- **批次与槽位**: `20270101-g41b` / `P11`
- **分类**: `B` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 1. 项目概述
交互式 Bak-Tang-Wiesenfeld 阿贝尔沙堆模拟器，支持画布点击投沙、中心千粒投沙、25×25/44×44/64×64 网格尺寸切换以及崩塌次数与波次（雪崩持续时间）实时统计。

## 2. 核心机制与 V2 实测结果
V2 在 Python 引擎中拦截 bool/非整型坐标输入、新增波次计数（waves）与 avalanche_history 记录以支持幂律分析；Web 端新增网格尺寸选择、画布点击局部投沙与 HiDPI 缩放，并通过阿贝尔交换律、1×1 边界耗散与波次单测验证。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/numpy/numpy

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent functional & code QA reviewer (R5)
- **评审与整改摘要**: R5 指出 drop(r,c) 未拒绝 bool 坐标、缺少雪崩波次统计及 Web 端缺少网格缩放与点击交互。V2 全部修复并补齐回归单测。
- **视觉/静态验证**: `static_js_syntax_and_python_unittest_verified_chromium_sandbox_blocked`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
