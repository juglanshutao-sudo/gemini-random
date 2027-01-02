# Frame-of-Reference (FOR) + Delta + ZigZag + 定宽位打包列存整数编解码引擎

- **Batch / Slot**: `20270101-g46a` / `P15`
- **Category**: `G` | **Exploration**: `False` | **Real-Demand**: `False`
- **Entry Point**: `src/engine.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

实现列式数据库核心无损整数压缩块格式：Frame-of-Reference (FOR) 基准偏移编码、Delta + ZigZag 差分有符号映射与任意位宽定宽位打包（含 `bit_width=0` 常量块）。

## Core Mechanism & Verified V2 Results

V2 采纳 R5 P1 整改：在 `pack_fixed_width`/`unpack_fixed_width` 中显式拒绝 `bool` 类型，在 FOR 与 Delta-ZigZag 编码前验证有符号 64 位整数边界（抛出 `ValueError` 而非底层 `struct.error`），并在解码端严格校验块字节长度以拒绝尾部垃圾字节；单测覆盖 64 位极值 `[-(1<<63), (1<<63)-1]`、空块与常量块。

## Reference Projects & Gap Analysis

- https://github.com/lemire/FastPFor
- https://github.com/apache/parquet-format
- https://github.com/duckdb/duckdb

**Gap Analysis**: 相较 Lemire FastPFor 与 Parquet/DuckDB 的 SIMD 位解包和 PFOR 异常值补丁机制，本纯 Python 引擎清晰实现标准 FOR 与 Delta-ZigZag 块帧格式，尚未实现 PFOR 异常值侧表（patching）。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R5 Interactive Studios & Systems QA)
- **Review Summary**: R5 发现 pack/unpack 接受 bool、超出 int64 抛原始 struct.error 及解码忽略尾部垃圾字节。V2 全部修复并通过 2/2 单测（含 64-bit 极值与压缩率验证）。
- **Visual Verification**: `not_applicable_library`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
