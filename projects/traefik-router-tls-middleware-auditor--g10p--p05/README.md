# Traefik Router, TLS & Middleware Security Auditor CLI

- **批次 / 槽位**: `20261230-g10p` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/traefik_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Traefik static/dynamic YAML security auditor catching insecure API/dashboard exposure, missing HTTP->HTTPS redirects, permissive TLS/CORS wildcards, and unauthenticated entrypoints.

## 核心机制

Multi-document YAML parser with yaml.YAMLError handling, recursive case-insensitive key normalization, strict :80/tcp + scheme: https redirect validation, regex CORS (.*) detection, and consistent TRF001-TRF008 rule IDs.

## V2–V3 实测结果与验收结论

All V2 Traefik static/dynamic YAML audit tests pass including malformed YAML handling, multi-doc streams, case-insensitive keys, :80/tcp redirects, and regex CORS.

## V2 独立对抗评审整改摘要

- Caught yaml.YAMLError cleanly and added multi-document YAML stream support plus recursive case-insensitive key normalization.
- Fixed TRF008 rule ID, tightened :80/tcp + scheme: https redirect verification, and flagged regex CORS (.*).

## 真实需求证据

- https://github.com/traefik/traefik/issues/10986
- https://github.com/traefik/traefik/issues/10707
- https://github.com/traefik/traefik/issues/10432
- https://github.com/traefik/traefik/issues/10186

## 参考项目与文献

- https://doc.traefik.io/traefik/reference/install-configuration/configuration-options/
- https://doc.traefik.io/traefik/master/reference/install-configuration/entrypoints/
- https://doc.traefik.io/traefik/contributing/security-decisions/
- https://github.com/owlsecx/OTraefikX
