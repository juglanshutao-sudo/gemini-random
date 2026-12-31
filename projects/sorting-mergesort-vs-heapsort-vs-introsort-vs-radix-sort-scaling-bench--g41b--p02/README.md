# 内存排序四算法分布与位宽敏感性基准台 (Mergesort vs Heapsort vs Introsort vs LSD Radix)

- **批次与槽位**: `20270101-g41b` / `P02`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 1. 项目概述
在单线程、5 种子×多规模（N∈[500,8000]）与多分布（30 位均匀随机、近乎有序、少唯一值 32）下，量化对比归并排序、堆排序、三路内省排序与 256 基 LSD 基数排序的延迟与均摊单元素成本。

## 2. 核心机制与 V2 实测结果
V2 修复归并排序逐段回拷开销改为 ping-pong 双缓冲交换，将内省排序改为零分配原地三数取中与原地堆排序回退并优先压大区间保证 O(log n) 栈深，基数排序统一转 Python int 防止 np.int64 宽跨度减法溢出，随机键扩展至 30 位（4 趟基数）；实测随机 N=8000 下 LSD Radix 2.7307 ms [2.6727, 2.7883] 最快，Introsort 6.2795 ms [5.4251, 9.2115] 领先 Mergesort 11.0698 ms 与 Heapsort 25.1934 ms；N=5000 少唯一值下 LSD Radix 0.5190 ms 与三路 Introsort 2.0610 ms 优势显著，而近乎有序下 Mergesort 2.3512 ms 优于 Introsort 10.9462 ms。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy
- https://github.com/grantjenks/python-sortedcontainers

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审与整改摘要**: R1 指出 mergesort 回拷开销、introsort 元组排序选轴与切片拷贝、20 位键宽偏袒基数排序；R2 复现 np.int64 宽跨度溢出与 base_bits<=0 未校验；R3 指出 Panel B 图例遮挡柱体与 Panel D Heapsort 标签被 Mergesort 圆点遮挡。V2 全部修复并重绘复验。
- **视觉/静态验证**: `passed_real_png_visual_inspection`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
