# Aho-Corasick 多模式串匹配自动机引擎 (Multi-Pattern Automaton Engine)

- **批次 / 槽位**: `20270101-g40a` / `P16`
- **分类**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `src/aho_corasick.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
纯 Python 实现 Trie + BFS 失配指针 + 输出链的线性时间 Aho-Corasick 多模式匹配自动机，支持全重叠匹配（find_all）与最左最长非重叠匹配（find_non_overlapping）。

## 核心机制与 V2 关键指标
V2 在构造器中拦截单个裸 str/bytes 误传（避免被按字符拆成单字模式串），校验模式元素与待匹配文本类型，并补齐空模式集与边界回归测试。

## 真实参照项目与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent QA reviewer (R5)
- **整改结论**: R5 发现 AhoCorasick('abc') 会静默拆分为单字符模式匹配。V2 增加裸 str/bytes 类型拦截与空模式集回归测试。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
