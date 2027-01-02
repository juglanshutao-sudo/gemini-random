# Apache Avro 二进制 ZigZag 编解码与 Schema 校验引擎

- **批次 / 槽位**: `20261231-g38b` / `P16`
- **分类**: `G` | **探索研发**: `False` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/avro_codec.py`

## 简介
零依赖纯 Python 实现的 Apache Avro 二进制编码引擎，完整支持 ZigZag varint、IEEE-754 float/double、record/array/map/enum/union/fixed 复合 Schema 校验与二进制块编解码。

## 核心机制与 V2 整改实测
V2 响应 R5 评审，禁止 float/double 接收 bool/str 防止 union 分支错配、为负数块计数的 array/map 解码加入内存上限防止畸形载荷 OOM，并严格拒绝末尾多余脏字节。

## 参照项目与差距分析
- https://github.com/apache/avro
- https://github.com/msgpack/msgpack-python
- https://github.com/grantjenks/python-sortedcontainers

**差距分析**: 官方 apache/avro Python 包体积较大且依赖外部安装；本引擎提供零依赖、可审计的 Avro 核心二进制与 Schema 校验内核。

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **视觉检查**: `not_applicable_library_engine`
- **结论**: R5 指出 float/double 接受 bool/str 破坏 union 分派（P0）、负块计数缺乏上限保护（P0）以及非零起始偏移跳过尾随字节校验（P1）。V2 全部修复并补充严格回归单测。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
