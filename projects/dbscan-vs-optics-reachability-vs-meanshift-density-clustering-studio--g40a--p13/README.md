# 密度聚类三算法交互对比工作室 (DBSCAN vs OPTICS vs Mean-Shift)

- **批次 / 槽位**: `20270101-g40a` / `P13`
- **分类**: `D` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
纯 NumPy 实现 DBSCAN、OPTICS 可达距离排序与高斯核 Mean-Shift 密度聚类，并配套 HTML5 Canvas 交互画布实时切换算法与邻域半径。

## 核心机制与 V2 关键指标
V2 为三大算法补全 min_pts/eps/bandwidth/max_iter/tol 与布尔/零列数组严格校验，并将前端画布从占位着色彻底升级为真实 JS DBSCAN、OPTICS 与 Mean-Shift 算法运行。

## 真实参照项目与差距分析
- https://github.com/JustGlowing/minisom/
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent QA reviewer (R5)
- **整改结论**: R5 查出 optics_ordering 缺少参数校验导致越界与误算，以及前端缺少 OPTICS 模式且着色硬编码。V2 全部重构修复并通过全量回归测试与 node --check。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
