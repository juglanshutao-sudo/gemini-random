# ESLint v9 Flat Config Migration Auditor CLI

- **批次 / 槽位**: `20261230-g8m3` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/eslint_flat_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline ESLint v9 flat config (eslint.config.*) migration auditor catching legacy eslintrc remnants, global ignores pitfalls, missing languageOptions, and package.json ESM mismatches.

## 核心机制

Single-pass JS comment/string lexer before rule matching and brace scanning, brace-depth languageOptions tracking, and non-dict package.json guards.

## V2–V3 实测结果与验收结论

All V2 flat-config migration tests pass with comment/string-safe scanning and nested languageOptions detection.

## V2 独立对抗评审整改摘要

- Added single-pass JS comment and string-literal lexer prior to line rules and brace scanner.
- Tracked brace depth for languageOptions blocks and guarded non-dict package.json payloads.

## 真实需求证据

- https://github.com/aws-amplify/amplify-backend/issues/3407
- https://github.com/eslint/eslint/issues/20442
- https://github.com/eslint/eslint/issues/18926
- https://github.com/eslint/eslint/issues/17831
- https://github.com/eslint/eslint/issues/17822

## 参考项目与文献

- https://github.com/eslint/eslint/blob/main/docs/src/use/configure/migration-guide.md
- https://github.com/eslint/rewrite/blob/main/packages/config-helpers/README.md
- https://tech.codmon.com/entry/2025/08/07/155156
