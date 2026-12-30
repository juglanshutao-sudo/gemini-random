# MessagePack Binary Wire Codec & Strict Ext/Timestamp Engine

- **Batch / Slot**: `20261231-g27m` / `P16`
- **Domain**: `G` | **Exploration R&D**: `False` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/msgpack_codec.py`

## 1. Overview & Core Mechanism
Pure-Python MessagePack wire-format encoder/decoder supporting primitives, float32/float64, bin/str, ext types, 32/64/96-bit timestamps, and strict security validation mode.

**Core Mechanism**: Spec-compliant pack/unpack with use_float32 option, Timestamp ext (-1) nanosecond range validation, and strict=True duplicate-key, non-canonical integer, UTF-8, and max-depth DoS guards.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/msgpack/msgpack-python
- https://github.com/vsergeev/u-msgpack-python
- https://github.com/msgpack-rpc/msgpack-rpc-java

**Gap Analysis**: Standard MessagePack libraries prioritize speed over strict canonical/duplicate-key wire auditing; this zero-dependency codec adds a `strict=True` security mode rejecting non-canonical encodings, duplicate map keys, invalid 64-bit timestamp nanoseconds, and excessive nesting depth.

## 3. Key Verification Results & Findings
完整实现 MessagePack 二进制协议编解码、`use_float32`、Ext 与 32/64/96 位时间戳及 `strict=True` 安全防畸形包校验。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
