# LZSS 滑动窗口哈希链压缩引擎 (4KB Window Hash-Chain Compressor)

- **批次与槽位**: `20261231-g39c` / `P15`
- **类别**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/lzss.py`

## 项目概述
纯 Python 实现的 4KB 滑动窗口三字节哈希链 LZSS 无损压缩与解压引擎，支持可调链长 max_chain、自描述魔数帧头与严格完整性校验。

## 核心实现与 V2 整改要点
V2 按 R5 评审修复 max_chain<=0/bool 未拦截问题，并在 decompress 末尾块强制校验未使用的高位标志位必须为 0，确保规范帧唯一性。

## 参考项目
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro
- https://github.com/grantjenks/python-sortedcontainers

## 真实需求证据
- N/A（非真实需求审计类项目）

## 评审与验证
- **评审覆盖**: 1 independent QA reviewer (R5 Functional/Code QA)
- **视觉验证**: `not_applicable_library`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
