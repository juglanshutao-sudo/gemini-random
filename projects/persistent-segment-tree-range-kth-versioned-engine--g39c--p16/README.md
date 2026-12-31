# 可持久化线段树与静态区间第 k 小引擎 (Persistent Segment Tree Engine)

- **批次与槽位**: `20261231-g39c` / `P16`
- **类别**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/persistent_segtree.py`

## 项目概述
基于不可变节点路径拷贝的可持久化线段树引擎，支持 O(log N) 版本化单点增量更新、历史版本区间求和及坐标压缩前缀树静态区间第 k 小查询。

## 核心实现与 V2 整改要点
V2 按 R5 评审消除数组元素、版本号、下标、增量 delta 及 k 参数中 bool 与 float 被静默强转的隐患，严格校验整型并补充回归测试。

## 参考项目
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro

## 真实需求证据
- N/A（非真实需求审计类项目）

## 评审与验证
- **评审覆盖**: 1 independent QA reviewer (R5 Functional/Code QA)
- **视觉验证**: `not_applicable_library`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
