# ULID 与 Crockford Base32 128-bit 编解码引擎

- **批次与槽位**：`20270101-g44e` / `P14`（分类 `E`）
- **入口文件**：`src/ulid_codec.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查状态**：`not_applicable_library_engine`

## 项目概述

零依赖纯 Python 实现完整 ULID（48-bit 毫秒时间戳 + 80-bit 随机熵）与 Crockford Base32 编解码引擎，支持大小写/易混淆字符容错（I/L→1、O→0）、UUID 128-bit 无损互转及严格单调时钟回拨安全生成器。

## 核心机制与 V2 整改亮点

V2 修复 `MonotonicULIDGenerator` 在系统时钟回拨（`ts_ms < last_ts`）时未保持单调递增反而回退时间戳的缺陷（R5 P1），并收紧解码器对非法连字符位置的过滤规则（拒绝非法连字符仅保留合法 Crockford 规范），补齐完整边界单测。

## 实测结论与关键能力

- **协议完备性**：严格校验 26 字符长度与首字符 `0`–`7`（防止 128-bit 溢出），支持 `ULID <-> 16 bytes <-> UUID` 无损互转。
- **单调性保障**：当遇到同毫秒或时钟回拨（`ts_ms <= last_ts`）时，锁定 `last_ts` 并将 80-bit 随机段加 1（溢出时显式抛出 `OverflowError`），保证全局字典序严格递增。

## 真实参照项目与差距分析

- **[ULID Official Specification](https://github.com/ulid/spec)**：定义了 26 字符 Crockford Base32 编码、最大首字符 `7` 溢出边界及同毫秒单调递增语义。
- **[ahawker/ulid (Python)](https://github.com/ahawker/ulid)**：社区 Python 库；本项目以零外部依赖实现时钟回拨单调递增、UUID 128-bit 互转与严格非法字符校验。
- **[oklog/ulid (Go)](https://github.com/oklog/ulid)**：Go 生态单调熵源参考；本项目在纯 Python 中复现回拨锁定 + 80-bit 熵递增机制。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
