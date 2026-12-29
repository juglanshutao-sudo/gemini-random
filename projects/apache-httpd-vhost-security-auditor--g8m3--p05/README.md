# Apache httpd VirtualHost Security Auditor CLI

- **批次 / 槽位**: `20261230-g8m3` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/apache_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Apache 2.4 httpd/VirtualHost security auditor checking TLS protocols, OpenSSL cipher lists, HSTS, ServerTokens, directory indexes, and proxy/SSRF risks.

## 核心机制

Backslash line-continuation joining, OpenSSL colon-delimited cipher term parser avoiding !aNULL false positives, Header unset HSTS rejection, and top-level global scope tracking.

## V2–V3 实测结果与验收结论

All V2 unit and regression tests pass with zero false positives on negated OpenSSL cipher terms and Header unset directives.

## V2 独立对抗评审整改摘要

- Joined trailing backslash line continuations before directive parsing.
- Replaced substring cipher match with OpenSSL ':' term parser to eliminate !aNULL false positives.
- Rejected Header unset for HSTS satisfaction and scoped global flags strictly to top-level context.

## 真实需求证据

- https://github.com/certbot/certbot/issues/10524
- https://github.com/certbot/certbot/issues/9695
- https://github.com/owasp-modsecurity/ModSecurity/issues/3509
- https://github.com/owasp-modsecurity/ModSecurity/issues/2873
- https://github.com/docker-library/httpd/issues/281

## 参考项目与文献

- https://github.com/nmwafa/cis-audit/blob/main/cis_apache_2.4.sh
- https://github.com/nikhil1232/apache-http-server-2.4-cis-benchmark-script
- https://github.com/sibersan/apache_audit_cve-2026-23918
- https://github.com/dev-sec/ansible-collection-hardening
