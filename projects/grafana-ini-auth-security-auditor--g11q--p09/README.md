# Grafana grafana.ini Authentication & Security Auditor CLI

- **批次 / 槽位**: `20261230-g11q` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/grafana_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Grafana grafana.ini authentication & security auditor catching anonymous admin/editor access, insecure cookies, disabled SameSite CSRF defense, HTTP plaintext server protocol, stored XSS disable_sanitize_html, clickjacking embedding, default/plaintext secrets, open signup, and unsigned plugins.

## 核心机制

Unquoted inline ;/# comment stripping, case-insensitive section/key lookup, GRF009 cookie_samesite=disabled/none check, GRF010 [server] protocol=http check, comma-filtered allow_loading_unsigned_plugins parsing, and GRF011 plaintext admin_password warning (allowing $__env/$__file/$__vault).

## V2–V3 实测结果与验收结论

All V2 Grafana auditor tests PASS including case-insensitive sections, inline ;/# comments, GRF009 cookie_samesite, GRF010 HTTP protocol, GRF011 plaintext admin_password, and comma-filtered unsigned plugins.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER unquoted inline ;/# comment stripping and case-insensitive INI section/key lookup.
- Added GRF009 (cookie_samesite disabled/none), GRF010 ([server] protocol=http), GRF011 (plaintext admin_password vs secret provider), and whitespace/empty-comma filtering on unsigned plugins.

## 真实需求证据

- https://github.com/grafana/grafana/issues/101836
- https://github.com/grafana/grafana/issues/93455
- https://github.com/grafana/grafana/issues/91670
- https://github.com/grafana/grafana/issues/76780
- https://github.com/grafana/grafana/issues/76609
- https://github.com/grafana/grafana/issues/62737

## 参考项目与文献

- https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/
- https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/
- https://grafana.com/docs/grafana/latest/administration/plugin-management/plugin-sign/
