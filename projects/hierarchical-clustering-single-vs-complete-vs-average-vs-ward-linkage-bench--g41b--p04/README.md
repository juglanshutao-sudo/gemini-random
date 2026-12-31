# 层次凝聚聚类四连接准则基准台 (Single vs Complete vs Average UPGMA vs Ward)

- **批次与槽位**: `20270101-g41b` / `P04`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 1. 项目概述
在单线程 BLAS、5 种子下，通过向量化 Lance-Williams 更新对比单连接、全连接、平均连接（UPGMA）与 Ward 连接在重叠高斯团（std=1.15）与非凸同心圆环（N∈[90,150]）上的 ARI 精度与运行扩展性。

## 2. 核心机制与 V2 实测结果
V2 将 Lance-Williams 距离更新彻底 NumPy 向量化消除 Python 内循环偏差，将高斯团标准差调至 1.15 打破 V1 全员 ARI=1.0 饱和现象，并加密同心圆环采样消除欠采样相变，同时补充 X 有限性检查与 ARI 等长校验；实测重叠高斯团 N=135 下 Average 0.6599 [0.3071, 0.7469]、Ward 0.5684 [0.5387, 0.5773]（IQR 最稳）、Complete 0.5351 显著优于链式崩塌的 Single 0.0002；非凸同心圆环 N=150 下 Single 以 ARI 1.0000 [1.0000, 1.0000] 完胜 Complete 0.2666、Average 0.1672 与 Ward 0.0149。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/JustGlowing/minisom/

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审与整改摘要**: R1 指出纯 Python Lance-Williams 循环偏慢、高斯团全员 ARI=1.0 无区分度及圆环 N=60 欠采样；R2 指出 ARI 未校验不等长输入与 NaN；R3 指出 Panel D Single 标签右边界裁剪与引线交叉。V2 全面修复并通过视觉复验。
- **视觉/静态验证**: `passed_real_png_visual_inspection`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
