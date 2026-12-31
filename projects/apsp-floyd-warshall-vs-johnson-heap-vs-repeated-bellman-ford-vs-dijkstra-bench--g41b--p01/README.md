# 全源最短路四算法同层公平基准台 (Floyd-Warshall vs Johnson vs 重复 Dijkstra vs 重复 Bellman-Ford)

- **批次与槽位**: `20270101-g41b` / `P01`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 1. 项目概述
在单线程 BLAS、5 种子与同层纯 Python 实现下，系统评测 Floyd-Warshall、Johnson（Bellman-Ford 重赋权+二叉堆）、重复 Dijkstra 与重复 Bellman-Ford 在稀疏扩展（E~3V）、稠密交叉（V=60, d∈[0.06,0.85]）及含负权边无负环场景下的耗时与正确性。

## 2. 核心机制与 V2 实测结果
V2 消除了 V1 中 NumPy 向量化 FW 与纯 Python 图算法跨层级对比偏差，统一负环检测与重赋权容差 eps=1e-12*max_w 彻底消除 Johnson 在 [-1e-9,-1e-12] 微小负环上的死循环，并新增负权边无负环基准组；实测稀疏 V=95 下重复 Dijkstra 5.8822 ms [2.9619, 5.9270] 与 Johnson 6.2795 ms [3.3350, 6.3325] 较纯 Python Floyd-Warshall 27.1844 ms 快 4.3x–4.6x；稠密 V=60 (d=0.85) 发生真实渐近交叉，Floyd-Warshall 8.0343 ms [5.6467, 10.5465] 反超 Johnson 12.7089 ms 与重复 Bellman-Ford 53.8271 ms；负权稀疏 V=60 下 Johnson 2.9774 ms 领先 Floyd-Warshall 6.6074 ms（Dijkstra 明确标为 N/A）。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审与整改摘要**: R1 指出 V1 中 Floyd-Warshall 用 NumPy 向量化而其余三法用纯 Python 导致稀疏图渐近交叉倒挂、环境变量晚于 numpy 导入、未测负权场景；R2 复现出 johnson_apsp 在 -5e-10 负环上因容差不一致死循环；R3 指出对数刻度偏疏。V2 全部修复并补齐微小负环/断连/平行边单测，V2 四联图经真实视觉复验通过。
- **视觉/静态验证**: `passed_real_png_visual_inspection`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
