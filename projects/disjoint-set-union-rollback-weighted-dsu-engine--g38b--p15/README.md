# 可回滚与带权并查集图算法引擎 (Rollback DSU & Weighted/Potential DSU)

- **批次 / 槽位**: `20261231-g38b` / `P15`
- **分类**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/dsu_engines.py`

## 简介
零依赖纯 Python 实现的可持久化回滚并查集（Rollback DSU，支持快照与时间线段树离线动态连通性）与带权势差并查集（Weighted DSU，支持差分约束一致性检测）。

## 核心机制与 V2 整改实测
V2 响应 R5 评审，将 WeightedDSU.find 改为迭代路径压缩避免深链递归栈溢出，并拦截 bool/NaN/Inf 非法权值输入，通过回滚一致性与差分约束单测。

## 参照项目与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**: Python 生态中缺少同时支持按秩合并快照回滚与带权势差矛盾检测的轻量零依赖并查集库；本引擎补齐离线动态图与差分约束能力。

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **视觉检查**: `not_applicable_library_engine`
- **结论**: R5 指出 WeightedDSU 递归 find 在链状图上可能触发 RecursionError 且接受 bool/NaN 权值污染势差计算。V2 改为迭代实现并严格校验有限实数权值。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
