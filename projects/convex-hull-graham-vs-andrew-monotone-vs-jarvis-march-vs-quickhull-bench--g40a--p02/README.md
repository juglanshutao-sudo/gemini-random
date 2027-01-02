# 二维凸包四算法标度基准台 (Andrew Monotone vs Graham Scan vs Quickhull vs Jarvis March)

- **批次 / 槽位**: `20270101-g40a` / `P02`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
在单线程、5 种子×均匀圆盘（N∈[300,3000], h~N^(1/3)）与圆周边界（N∈[150,900], h=N）下，系统对比 Andrew 单调链、Graham 扫描、Quickhull 与 Jarvis 步进法的渐近运行延迟与凸包一致性。

## 核心机制与 V2 关键指标
V2 将 Quickhull 改造为迭代栈 + 单趟最远点查找与划分（消除 3 趟冗余遍历与递归栈深风险），统一四算法输出为逆时针且字典序最小起点规范化表示（含共线退化点集），补充分布名/负点数校验与多批次中位数计时；实测圆盘 N=3000 下 Quickhull 最快达 1.253 ms（较 Andrew 1.88 ms 提速 1.5×，Graham 1.987 ms，Jarvis 15.9 ms）；圆周 h=N=900 下 Andrew 最快 0.5825 ms（Graham 0.6008 ms，Quickhull 1.457 ms，Jarvis 89.12 ms 慢 151×）。

## 基准测试图表
![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **整改结论**: R1 指出 Quickhull 三趟列表推导拉低性能及单批计时噪声；R2 发现 Quickhull 共线输出序不一致与未知 dist 静默回退；R3 指出 Panel D 左侧标签贴轴及 Panel C 基准线缺失。V2 全部修复并完成 V2 图表二次视觉复验。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
