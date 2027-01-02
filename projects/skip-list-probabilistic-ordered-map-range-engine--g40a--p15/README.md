# 跳表概率有序映射与范围查询引擎 (Skip List Ordered Map & Range Engine)

- **批次 / 槽位**: `20270101-g40a` / `P15`
- **分类**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `src/skiplist.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
纯 Python 确定性可复现跳表有序字典引擎，支持期望 O(log n) 增删查、floor/ceiling 前驱后继查询及闭区间范围扫描 range_items。

## 核心机制与 V2 关键指标
V2 拦截 float('nan') 键防止链表结构破坏与历史键丢失，拒绝 bool 键/种子避免与整型碰撞，并补齐文档承诺的 floor() 与 ceiling() 前驱后继方法。

## 真实参照项目与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent QA reviewer (R5)
- **整改结论**: R5 查出 NaN 键破坏跳表有序性导致 range_items 丢数据、bool 键碰撞及缺失 floor/ceiling 方法。V2 全部修复并新增回归测试。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
