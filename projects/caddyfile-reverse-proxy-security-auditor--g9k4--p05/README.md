# Caddyfile Reverse Proxy & TLS Security Auditor CLI

- **批次 / 槽位**: `20261230-g9k4` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/caddy_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Caddyfile security auditor detecting exposed admin APIs, SSRF dynamic reverse_proxy upstreams, missing per-site HSTS, insecure TLS skip-verify, and directory browsing.

## 核心机制

Quote-aware comment stripper, per-site HSTS max-age>0 enforcement, multiline file_server { browse } block detection, admin 0.0.0.0:2019 (CAD011) exposure checks, and dynamic placeholder SSRF detection.

## V2–V3 实测结果与验收结论

All V2 Caddyfile security audit unit and regression tests pass with zero false positives on quoted # tokens and per-site HSTS verification.

## V2 独立对抗评审整改摘要

- Enforced per-site HSTS with max-age>0 validation and added quote-aware # comment stripping.
- Added multiline file_server { browse } detection, exposed admin 0.0.0.0:2019 (CAD011), and to {http.request.*} SSRF checks.

## 真实需求证据

- https://github.com/caddyserver/caddy/issues/8568
- https://github.com/caddyserver/caddy/issues/7311
- https://github.com/caddyserver/caddy/issues/6936
- https://github.com/caddyserver/caddy/issues/6783

## 参考项目与文献

- https://caddyserver.com/docs/caddyfile/directives/reverse_proxy
- https://caddyserver.com/docs/caddyfile/directives/header
- https://caddyserver.com/docs/automatic-https
- https://caddyserver.com/docs/quick-starts/reverse-proxy
