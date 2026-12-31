# RFC 4506 XDR 规范二进制线协议编解码引擎

- **批次 / 槽位**: `20261231-g35y` / `P16`
- **类别**: `Category G` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/xdr_codec.py`

## 项目简介
遵循 IETF RFC 4506 规范的严格大端 4 字节对齐 XDR 二进制编解码引擎，支持 int/uint/hyper/uhyper/float/double/opaque/string/array/union，拒绝非零填充字节、非法 UTF-8、尾随垃圾字节与非规范浮点。

## 核心机制与 V2 整改亮点
V2 在严格模式下拒绝 NaN/Inf、将 -0.0 规范化为 +0.0、补全 pack_float/unpack_float 与 pack_uhyper/unpack_uhyper 并新增 expect_eof() 尾随字节检查。

## 关键实测指标
Strict RFC 4506 round-trip + NaN/Inf rejection + -0.0 canonicalization + expect_eof() + float/uhyper unittest PASS.

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## 参照项目与差距分析
- https://github.com/msgpack/msgpack-python
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy

**差距分析**：针对 Python 3.13 移除标准库 xdrlib 的现实缺口，提供零依赖、带规范唯一性约束与严格填充/尾随字节校验的现代 RFC 4506 替代引擎。
