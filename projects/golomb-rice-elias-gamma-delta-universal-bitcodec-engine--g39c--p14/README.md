# 通用整数位流编解码引擎 (Elias Gamma/Delta & Golomb-Rice BitCodec)

- **批次与槽位**: `20261231-g39c` / `P14`
- **类别**: `E` | **探索研发**: `False` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/universal_codec.py`

## 项目概述
零依赖纯 Python 通用变长整数编解码引擎，完整实现 Elias Gamma、Elias Delta、截断二进制 Golomb、Rice 编码及字节对齐位流封包/解包。

## 核心实现与 V2 整改要点
V2 按 R5 评审为全部编码器加入严格 int（排斥 bool/float）校验，为全部解码器与 pack_bits 补充负偏移 pos<0 与非二进制字符集拦截，新增边界回归用例。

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
