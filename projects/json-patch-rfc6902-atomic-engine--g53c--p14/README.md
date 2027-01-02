# RFC 6902 JSON Patch & RFC 6901 JSON Pointer Atomic Engine + Diff Generator

- **批次 / 槽位**: `20270102-g53c` / `P14`
- **类别**: `G` (交互式 Canvas / 基础系统引擎)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `3/3 unittest (-W error::ResourceWarning)`

## 项目简介
Zero-dependency strict RFC 6902 JSON Patch and RFC 6901 JSON Pointer engine with atomic rollback semantics (add, remove, replace, move, copy, test), minimal diff generation, and strict pointer/index validation.

## 核心发现与工程亮点
Guarantees zero partial mutation on failed patch sequences via atomic execution, strictly rejecting malformed RFC 6901 ~ escapes, non-string path/from fields, leading-zero or Unicode array indices, and invalid self-prefix moves.

## 真实优秀参照项目与差距分析
- **[RFC 6902 (JSON Patch) & RFC 6901 (JSON Pointer)](https://datatracker.ietf.org/doc/html/rfc6902)** — 差距分析：IETF specification without reference Python implementation.
- **[python-json-patch (stefankoegl)](https://github.com/stefankoegl/python-json-patch)** — 差距分析：Third-party package; our engine provides a clean zero-dependency atomic implementation with strict RFC 6901 escape/index hardening.
- **[fast-json-patch (JS)](https://github.com/Starcounter-Jack/JSON-Patch)** — 差距分析：JavaScript ecosystem library rather than pure-Python stdlib engine.

## 独立审查与 V2 修复摘要
R5 caught invalid RFC 6901 ~ escape acceptance, non-str from/path handling, and Unicode digits in _parse_index; V2 enforced ASCII-digit regex, strict escape validation, and type checks (3/3 unittest).

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
