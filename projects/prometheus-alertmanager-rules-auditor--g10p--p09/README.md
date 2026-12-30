# Prometheus Alerting Rules & Alertmanager Config Security Auditor CLI

- **批次 / 槽位**: `20261230-g10p` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/prom_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Prometheus alerting rules and Alertmanager YAML auditor detecting short rate()/increase() lookback windows, missing for/severity labels, recursive route loops, plaintext webhook/bearer secrets, and SSRF-prone receiver URLs.

## 核心机制

Balanced-parenthesis rate()/increase() lookback scanner (handling regex label matchers with parentheses), urlparse hostname SSRF validation (blocking 127.0.0.1.evil.com), recursive route.routes traversal, and http_config.bearer_token scanning across all *_configs.

## V2–V3 实测结果与验收结论

All V2 Prometheus & Alertmanager audit tests pass including malformed YAML handling, nested route.routes, urlparse SSRF checks, balanced-paren PromQL rate() windows, and bearer_token leaks.

## V2 独立对抗评审整改摘要

- Caught yaml.YAMLError, added recursive route.routes auditing, and replaced substring localhost check with urlparse hostname validation.
- Implemented balanced-parenthesis rate()/increase() scanner (fixing {job=~'(a|b)'}[10s]) and scanned http_config.bearer_token across all *_configs.

## 真实需求证据

- https://github.com/prometheus/alertmanager/issues/5805
- https://github.com/prometheus/prometheus/issues/19432
- https://github.com/prometheus/alertmanager/issues/3920
- https://github.com/cloudflare/pint/issues/966

## 参考项目与文献

- https://github.com/cloudflare/pint
- https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/
- https://prometheus.io/docs/alerting/latest/configuration/
- https://github.com/samber/awesome-prometheus-alerts
