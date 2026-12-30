# MySQL & MariaDB my.cnf Security Hardening Auditor CLI

- **批次 / 槽位**: `20261230-g11q` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/mysql_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline MySQL & MariaDB my.cnf security hardening auditor checking skip-grant-tables, local_infile, exposed bind-address lists, require_secure_transport, secure_file_priv, symbolic-links, strict sql_mode, and deprecated TLS versions.

## 核心机制

Unquoted inline #/; comment pre-stripping, versioned section merging (mysqld-*, mariadb-*), loose_ prefix stripping, truthy-aware skip_grant_tables (fixing 0/OFF FP), comma-separated/bracketed bind-address parsing, broad secure_file_priv (/ /tmp /etc) flagging, and MYS008 TLSv1/TLSv1.1 check.

## V2–V3 实测结果与验收结论

All V2 MySQL/MariaDB auditor tests PASS including inline comments, loose_ prefix, versioned [mysqld-8.0] sections, skip-grant-tables=0 no-FP, multi-address bind-address, broad secure_file_priv, and MYS008 TLSv1.1 detection.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER unquoted inline #/; comment stripping and skip-grant-tables=0/OFF false positive.
- Added loose_ prefix stripping, versioned mysqld-*/mariadb-* section merging, comma-separated bind-address parsing, overly broad secure_file_priv flagging, and MYS008 TLSv1/TLSv1.1 rule.

## 真实需求证据

- https://github.com/docker-library/mysql/issues/1131
- https://github.com/bitnami/containers/issues/71303
- https://github.com/docker-library/mysql/issues/1059
- https://github.com/dev-sec/ansible-collection-hardening/issues/643
- https://github.com/docker-library/mysql/issues/949

## 参考项目与文献

- https://dev.mysql.com/doc/refman/9.6/en/load-data-local-security.html
- https://dev.mysql.com/doc/refman/8.1/en/security-options.html
- https://mariadb.com/docs/server/security/securing-mariadb
- https://github.com/dev-sec/ansible-collection-hardening
