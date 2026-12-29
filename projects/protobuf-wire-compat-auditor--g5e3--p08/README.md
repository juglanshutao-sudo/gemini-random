# Protobuf Wire-Compatibility Auditor CLI

- **Batch / Slot**: `20261230-g5e3` / `P08`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/proto_auditor.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Zero-dependency .proto wire-compatibility auditor checking nested messages, enums, oneof blocks, reserved N to max ranges, wire-type changes, narrowing/signedness/bool incompatibilities, and non-zero enum renames.

## Core Mechanism

Brace-counting recursive parser tracking fully qualified names across nested message/enum/oneof blocks, string-aware comment stripping, reserved N to max support, and PB001–PB010 wire/JSON compatibility rules.

## Verified Results & Findings

Prevents silent wire corruption by flagging field tag reuse, unreserved deleted tags, int32/sint32/int64/bool incompatibilities, oneof membership changes, and JSON-breaking non-zero enum renames (PB010).

## V2 Adversarial Review Remediation

- Rebuilt parser with brace-counting recursive descent supporting nested message/enum/oneof FQNs and semicolon-delimited statements.
- Added string-aware comment stripping and reserved N to max range handling.
- Added narrowing/signedness/bool wire checks and PB010 non-zero enum rename detection.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified Real-Demand Evidence (2023–2026)

- https://github.com/bufbuild/buf/issues/3552
- https://github.com/bufbuild/buf/issues/3899
- https://github.com/protocolbuffers/protobuf/issues/26123

## Verified References

- https://github.com/bufbuild/buf
- https://github.com/yoheimuta/protolint
- https://github.com/protocolbuffers/protobuf
