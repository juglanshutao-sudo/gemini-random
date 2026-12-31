# 数值求积四方法收敛基准台 (Composite Simpson vs Romberg vs Gauss-Legendre vs Clenshaw-Curtis)

- **批次 / 槽位**: `20270101-g40a` / `P04`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
在单线程、5 组平移/频率参数×节点预算 N∈{9,17,33,65} 下，系统对比复化辛普森、龙贝格外推、高斯-勒让德求积与 Clenshaw-Curtis（FFT）在 Runge 函数与高频振荡积分上的收敛精度与计算耗时。

## 核心机制与 V2 关键指标
V2 为 Gauss-Legendre 增加节点权重缓存（lru_cache）消除重复特征值求解惩罚，将 Romberg 改造为单次向量化网格求值对齐调用开销，支持标量返回被积函数并校验 n_pts>=2，明确标注 5 组参数与 float64 机器精度基线；实测 Runge N=65 下 Gauss-Legendre 达最高精度 5.677e-12 且最快 0.006963 ms，Clenshaw-Curtis 精度 9.881e-12（0.01523 ms），Simpson 9.161e-09（0.01152 ms），Romberg 2.27e-06（0.02832 ms）；振荡积分 N=65 下 GL 与 CC 均触达 1e-15~1e-16 浮点极限。

## 基准测试图表
![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **整改结论**: R1 指出 Gauss-Legendre 计时内重复调用 leggauss 导致 56.5× 偏差及 Romberg 多次切片调用；R2 发现标量函数 lambda x: 1.0 崩溃与 n_pts<=0 静默截断；R3 指出 Panel D Clenshaw-Curtis 左轴裁剪及横轴刻度未对齐节点数。V2 全部修复并视觉复验通过。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
