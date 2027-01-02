# Ansible Playbook Security & Idempotency Auditor CLI

- **批次 / 槽位**: `20261230-g11q` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/ansible_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Ansible playbook and task-list YAML security & idempotency auditor catching play-level root escalation, non-idempotent shell/command tasks, curl/wget pipe-to-shell RCE patterns, disabled TLS verification, secret leaks without no_log, and world-writable modes.

## 核心机制

Recursive _walk_tasks across arbitrary-depth block/rescue/always with play/block no_log inheritance, YAML octal int & symbolic world-writable mode bitmask checks, curl/wget pipe-to-shell regex, _as_bool coercion, free-form creates=/removes= detection, and parameter-scoped secret scanning.

## V2–V3 实测结果与验收结论

All V2 Ansible auditor tests PASS including nested block/rescue/always traversal, unquoted YAML octal 0o777 & '1777' modes, wget|/bin/bash regex, string booleans, free-form creates=, and play-level no_log inheritance.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER nested block/rescue/always traversal and unquoted YAML octal int mode (0o777 / '1777') detection via mode & 0o002.
- Expanded ANS003 to curl/wget pipe-to-shell regex, coerced become/validate_certs via _as_bool, recognized free-form creates=/removes=, and scoped ANS005 secret detection with play/block no_log inheritance.

## 真实需求证据

- https://github.com/ansible/ansible-lint/issues/4540
- https://github.com/ansible/ansible-lint/issues/4493
- https://github.com/ansible/ansible-lint/issues/4386
- https://github.com/ansible/ansible/issues/83323

## 参考项目与文献

- https://docs.ansible.com/projects/lint/rules/no-log-password/
- https://docs.ansible.com/projects/lint/usage/
- https://ansible.readthedocs.io/projects/lint/rules/
- https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_secret_masking.html
