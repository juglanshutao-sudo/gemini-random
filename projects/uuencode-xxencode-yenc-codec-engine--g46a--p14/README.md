# 零依赖 POSIX UUencode、XXencode 与 Usenet yEnc (CRC32) 编解码引擎

- **Batch / Slot**: `20270101-g46a` / `P14`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `False`
- **Entry Point**: `src/engine.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

纯 Python 零依赖实现历史经典二进制文本传输编码三件套：POSIX UUencode、EBCDIC 安全 XXencode 与高密度 Usenet yEnc（含 NUL/CR/LF/=/行首点号转义与 CRC32 校验）。

## Core Mechanism & Verified V2 Results

V2 采纳 R5 P1 整改：为 `uu_decode`/`xx_decode` 增加单行长度 `<= 45`、编码体长度 4 的倍数与截断校验，避免畸形行静默返回空字节；为 `yenc_encode` 拒绝 `line_len < 1`；为 `yenc_decode` 增加 `=ybegin`/`=yend` `size=` 一致性校验与 CRC32 十六进制格式校验。

## Reference Projects & Gap Analysis

- https://github.com/python/cpython
- https://github.com/animetosho/node-yencode
- https://github.com/sabnzbd/sabyenc

**Gap Analysis**: 相较 sabyenc 的 SIMD C 扩展（支持多段 `=ypart`），本引擎面向协议学习与无外部依赖工具链，覆盖单段完整 yEnc/UU/XX 规范，暂未实现多段 `=ypart` 分片重组。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R5 Interactive Studios & Systems QA)
- **Review Summary**: R5 发现 uu_decode/xx_decode 静默截断畸形行、yenc_encode 允许 line_len<=0 及 yenc_decode 未校验 size= 与 CRC 格式。V2 全部修复并通过 2/2 全 256 字节与对抗单测。
- **Visual Verification**: `not_applicable_library`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
