# AVL 自平衡不可变 Rope 文本缓冲引擎

- **批次与槽位**: `20270101-g41b` / `P15`
- **分类**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/rope.py`

## 1. 项目概述
纯 Python 实现的 AVL 自平衡不可变 Rope 文本数据结构引擎，支持 O(log N) 级拼接（concat）、切分（split）、插入（insert）、删除（delete）与随机字符索引（char_at），原生安全支持 UTF-8/Emoji。

## 2. 核心机制与 V2 实测结果
V2 彻底修复 P0 级连续 concat 退化为链表导致 RecursionError 的缺陷：引入节点高度维护、AVL 旋转重平衡（_rebalance/_join）、短叶合并（LEAF_MAX=64）以及迭代栈版 __str__；实测连续 2000 次单字符 concat 后树高严格小于 25 且完整还原，无任何递归栈溢出。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent functional & code QA reviewer (R5)
- **评审与整改摘要**: R5 复现 1500 次连续 concat 触发 RecursionError。V2 引入完整 AVL 平衡与迭代字符串展开，2000 次连续 concat 树高 < 25 且通过多字节 Unicode/Emoji 切分单测。
- **视觉/静态验证**: `not_applicable_python_engine`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
