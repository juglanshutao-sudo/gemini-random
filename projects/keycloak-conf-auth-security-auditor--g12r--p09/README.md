# Keycloak keycloak.conf Auth, TLS & Reverse-Proxy Security Auditor CLI

- **批次 / 槽位**: `20261230-g12r` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/keycloak_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Keycloak keycloak.conf security auditor detecting deprecated legacy proxy=edge/passthrough, plaintext HTTP without modern proxy-headers, hostname-strict=false or missing hostname, embedded H2 databases (dev-file/dev-mem/h2/jdbc:h2:), weak https-protocols, hardcoded db-password, and HTTP management exposure.

## 核心机制

Quote-aware inline '#' stripping, explicit KCL007 deprecation flagging for legacy proxy=edge/reencrypt/passthrough (no longer suppressing KCL001/KCL004), H2 & jdbc:h2: detection, KCL006 weak https-protocols parser, KCL008 http-management-scheme=http check, and ${...} expression allowlist.

## V2–V3 实测结果与验收结论

All V2 Keycloak auditor tests PASS including deprecated proxy=edge detection without suppressing TLS rules, db=h2 detection, weak https-protocols=TLSv1,TLSv1.1, http-management-scheme=http, and no-space inline # comment parsing.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER legacy proxy=edge bypass by flagging KCL007 and requiring modern proxy-headers=xforwarded|forwarded + hostname for proxy TLS termination.
- Added db=h2 / jdbc:h2: detection, KCL006 weak https-protocols check, KCL008 management HTTP exposure check, and quote-aware '#' stripping without leading whitespace.

## 真实需求证据

- https://github.com/keycloak/keycloak/issues/52058
- https://github.com/keycloak/keycloak/issues/43941
- https://github.com/keycloak/keycloak/issues/41881
- https://github.com/keycloak/keycloak/issues/30945
- https://github.com/keycloak/keycloak/issues/30853

## 参考项目与文献

- https://www.keycloak.org/server/reverseproxy
- https://www.keycloak.org/server/hostname
- https://www.keycloak.org/server/haproxy-reencrypt
- https://www.keycloak.org/securing-apps/oidc-layers
