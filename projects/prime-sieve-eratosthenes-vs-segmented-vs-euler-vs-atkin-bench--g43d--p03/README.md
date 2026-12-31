# 素数筛法四算法基准台 (经典埃氏筛 vs 分段筛 vs 欧拉线性筛 vs Atkin 筛)

- **批次 / 槽位**: `20270101-g43d` / `P03`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
在纯 Python 同执行层下对比奇数埃氏筛、缓存友好分段埃氏筛、欧拉线性筛（最小素因子）与模 12 二次型 Atkin 筛在 N∈[10k, 300k] 范围内的运行时间与 tracemalloc 峰值内存占用。

## 核心机制与 V2 关键结论
V2 修复 sieve_segmented 未校验 segment_size<=0 导致的死循环（P0），修正 Atkin 模 12 文档说明，将 Panel B 升级为 tracemalloc 真实峰值内存（KB）对比以消除操作口径偏差与蓝橙曲线重叠；实测 N=300,000 时分段埃氏筛以 10.1694 ms 与 1,059.34 KB 双项领先（较奇数埃氏筛 15.4539 ms / 1,374.71 KB 与欧拉筛 30.8067 ms 均占优）。

## 基准图表 (V2 视觉复验通过)
![benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/kimwalisch/primesieve
- https://github.com/sympy/sympy
- https://github.com/numpy/numpy

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Edge-Cases, R3 Visual/Stats)
- **整改摘要**: R2 发现 sieve_segmented(segment_size=0) 死循环（P0）及多段边界未覆盖；R1/R3 指出 V1 Panel B 操作数口径偏袒 Atkin 且橙线完全遮挡蓝线。V2 全部修复并改用真实峰值内存双联图。
- **视觉检查**: `passed_real_png_visual_inspection`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
