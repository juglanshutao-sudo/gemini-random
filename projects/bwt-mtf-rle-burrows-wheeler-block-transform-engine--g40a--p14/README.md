# BWT + MTF + Zero-RLE 无损块变换压缩引擎 (Burrows-Wheeler Block Codec)

- **批次 / 槽位**: `20270101-g40a` / `P14`
- **分类**: `E` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `src/bwt_codec.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
纯 Python 实现 Burrows-Wheeler 块排序变换（含 LF-Mapping 逆变换）、Move-To-Front 编码与零游程编码的完整 BWT1 无损压缩/解压流水线。

## 核心机制与 V2 关键指标
V2 将 bwt_decode 的 primary 布尔/整型校验前移至空块分支之前，并为 mtf_encode/mtf_decode/rle_zero_encode/rle_zero_decode/decompress_block 统一补充 bytes/bytearray 类型校验。

## 真实参照项目与差距分析
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro
- https://github.com/grantjenks/python-sortedcontainers

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent QA reviewer (R5)
- **整改结论**: R5 指出 bwt_decode(b'', False) 未报错及多个子函数缺少 bytes 类型校验。V2 全部修复并新增类型回归测试。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
