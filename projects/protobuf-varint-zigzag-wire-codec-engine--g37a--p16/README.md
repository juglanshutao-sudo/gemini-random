# Protobuf Wire Format (Varint / ZigZag / Length-Delimited) 编解码引擎

- **批次 / 槽位**: `20261231-g37a` / `P16`
- **类别**: `G`（探索研发：`False`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/proto_wire.py`

## 项目简介
零依赖纯 Python 实现 Protocol Buffers 二进制 Wire Format 核心编解码器，涵盖无符号 64-bit Varint、有符号 ZigZag 映射、Fixed32/64 与 Length-Delimited 字段打包与流式解包。

## 核心机制与 V2 整改亮点
严格遵循 Protobuf 二进制线缆规范实现字段标签与类型编解码；V2 拦截 Python `bool` 伪装为 `int`（P0）、拒绝超过 10 字节或非规范尾零过长 Varint 编码（P1）并对 `zigzag_decode` 施加 64 位无符号边界校验。

## 参照项目与差距分析
- https://github.com/msgpack/msgpack-python
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/numpy/numpy

**差距分析**：官方 protobuf 运行时依赖代码生成与 C 扩展；本引擎提供轻量透明、可教学与可嵌入协议逆向/测试的纯 Python Wire Format 规范实现。

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **评审摘要**：R5 发现 `bool` 被当作 `int` 静默编码（P0）、非规范过长 Varint 未拒绝与 `zigzag_decode` 无上界校验（P1）。V2 全部修复并补充边界单测通过。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
