# GitLab CI Pipeline Security Auditor CLI

- **批次 / 槽位**: `20261230-g8m3` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/gitlab_ci_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline .gitlab-ci.yml security auditor detecting unpinned images, secret leaks, curl-to-shell, sudo escalation, and insecure variables across extends chains and !reference tags.

## 核心机制

YAML extends chain resolution, !reference script lookup, default: and job-level variables auditing, /usr/bin/env & .env false-positive filtering, and non-string image guards.

## V2–V3 实测结果与验收结论

All V2 pipeline audit tests pass including extends inheritance, !reference blocks, and default/job variable checks.

## V2 独立对抗评审整改摘要

- Resolved extends: inheritance chains and !reference script lookups.
- Audited default: and job-level variables: blocks and guarded non-string image definitions.
- Eliminated /usr/bin/env and .env false positives and added sudo /bin/bash detection.

## 真实需求证据

- https://github.com/glsec/glsec/issues/1580
- https://github.com/aws-samples/sample-eks-nitro-sandbox/issues/25
- https://github.com/firecow/gitlab-ci-local/issues/1642
- https://github.com/bridgecrewio/checkov/issues/6711

## 参考项目与文献

- https://github.com/glsec/glsec
- https://github.com/Jo-Jo98/ciguard
- https://github.com/cyfinoid/cicd-audit-rules
