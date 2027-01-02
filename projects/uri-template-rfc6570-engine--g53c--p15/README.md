# RFC 6570 Level 1–4 URI Template Parser & Expander Engine

- **批次 / 槽位**: `20270102-g53c` / `P15`
- **类别**: `G` (交互式 Canvas / 基础系统引擎)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning)`

## 项目简介
Zero-dependency RFC 6570 Level 1–4 URI Template engine supporting all 8 operators (simple, +, #, ., /, ;, ?, &), prefix (:n) and explode (*) modifiers, strict percent-encoding, and RFC-compliant variable grammar validation.

## 核心发现与工程亮点
Passes full Level 1–4 operator and modifier test matrix, strictly rejecting prefix :n on composite list/dict values, enforcing RFC 6570 varname syntax, and handling empty associative-array values cleanly.

## 真实优秀参照项目与差距分析
- **[RFC 6570 (URI Template)](https://datatracker.ietf.org/doc/html/rfc6570)** — 差距分析：IETF specification without standalone Python runtime.
- **[uritemplate (python-hyper)](https://github.com/python-hyper/uritemplate)** — 差距分析：External package; our implementation provides compact zero-dependency Level 1-4 expansion with strict grammar rejection.
- **[uritemplate-test (Official RFC 6570 Test Suite)](https://github.com/uri-templates/uritemplate-test)** — 差距分析：JSON test vectors rather than an executable engine.

## 独立审查与 V2 修复摘要
R5 caught :n prefix allowed on list/dict, loose VAR_RE grammar, and empty dict value edge case; V2 tightened RFC 6570 grammar and modifier validation (2/2 unittest).

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
