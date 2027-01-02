# AWS S3 Bucket Policy & ACL Public Exposure Auditor CLI

- **批次 / 槽位**: `20261230-g8m3` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/s3_policy_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline AWS S3 bucket policy, ACL, and Public Access Block auditor detecting public principals, NotAction bypasses, weak Condition operators, and missing TLS-only Deny statements.

## 核心机制

Strict restricting-condition whitelist rejecting StringNotEquals/wildcard bypasses, NotAction public-access detection, s3:* + /* TLS Deny verification, and malformed Grantee guards.

## V2–V3 实测结果与验收结论

All V2 S3 policy audit tests pass including NotAction bypasses, StringNotEquals/wildcard Condition bypasses, and malformed ACL Grantees.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER _has_restricting_condition bypass (StringNotEquals and wildcard values) and added NotAction detection.
- Required s3:* and /* resource coverage in _enforces_tls_deny and guarded malformed Grantee entries.

## 真实需求证据

- https://github.com/prowler-cloud/prowler/issues/13080
- https://github.com/prowler-cloud/prowler/issues/4257
- https://github.com/aquasecurity/trivy/issues/7239
- https://github.com/bridgecrewio/checkov/issues/4884

## 参考项目与文献

- https://github.com/TocConsulting/s3-security-scanner
- https://github.com/prowler-cloud/prowler
- https://github.com/scalefactory/s3audit-ts
- https://github.com/andywirv/aws-s3-audit
