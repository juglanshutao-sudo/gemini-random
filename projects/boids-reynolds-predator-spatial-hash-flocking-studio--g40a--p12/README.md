# 雷诺兹鸟群空间哈希与捕食者避障仿真工作室 (Boids Spatial-Hash Flocking Studio)

- **批次 / 槽位**: `20270101-g40a` / `P12`
- **分类**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
基于环形周期边界空间哈希加速的 Reynolds 鸟群仿真引擎（分离/对齐/凝聚 + 捕食者躲避）与 HTML5 Canvas 实时调参工作室。

## 核心机制与 V2 关键指标
V2 补齐 NaN/Inf/bool 严格参数校验防止速度与坐标中毒，修复环形边界跨边邻域感知（网格取模 + 最小镜像距离），并在 Python 与前端 Canvas 同步实现空间哈希邻域查询与红色捕食者追逐避障。

## 真实参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent QA reviewer (R5)
- **整改结论**: R5 指出 NaN/Inf/bool 污染仿真状态、跨环形边界邻域失效及前端缺少空间哈希与捕食者。V2 全部修复并补齐跨边界回归测试。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
