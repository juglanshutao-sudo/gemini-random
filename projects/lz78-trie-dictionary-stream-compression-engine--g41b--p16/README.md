# LZ78 整数节点 Trie 字典流压缩引擎

- **批次与槽位**: `20270101-g41b` / `P16`
- **分类**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/lz78.py`

## 1. 项目概述
纯 Python 实现的 LZ78 字典流无损编解码引擎，采用 16 位词典冻结策略（65535 词条上限）与严格末尾哨兵帧校验。

## 2. 核心机制与 V2 实测结果
V2 将字典树升级为 O(1) 整数节点转移表 (parent_id, byte) -> child_id 消除长匹配下的二次字节拼接拷贝，并在解压器中严格拦截流中段出现的 EOF 哨兵 (idx, 256) 防止畸形流静默吞尾；完整通过空流、单字节、尾部未闭合匹配、4KB 随机流与畸形流拒收测试。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro
- https://github.com/grantjenks/python-sortedcontainers

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent functional & code QA reviewer (R5)
- **评审与整改摘要**: R5 发现解压器接受中段 EOF 哨兵 (idx, 256)、bytes 键重复拼接及注释不一致。V2 升级整数节点 Trie 并强化畸形流校验，全部单测通过。
- **视觉/静态验证**: `not_applicable_python_engine`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
