# Zero-Dependency Ansible Playbook Security & Idempotency Auditor

- **项目编号**：`ansible-playbook-sec-lint--gem15b4--p05`（批次 `20261230-gem-15b4` / 槽位 `P05`）
- **分类**：C · 工程审计与开发工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`ansible_sec_lint.py`

## 简介
Zero-dependency Python CLI auditing Ansible YAML playbooks against 7 DevSecOps rules (ANS-001..ANS-007) with play/task-scoped become/become_user tracking, explicit root privilege flagging, inline key=value module argument inspection, mixed literal+Jinja secret detection, and benign metadata suffix exclusions.

## 真实需求证据
Infrastructure and SRE teams routinely deploy Ansible playbooks in CI/CD pipelines where disabled TLS checks (validate_certs: no), hardcoded secrets, world-writable modes, or unscoped root escalation introduce production vulnerabilities; teams need a fast zero-dependency pre-commit linter.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Scoped become/become_user per play/task block and flagged become_user: root; excluded benign secret metadata suffixes (_file, _path, _ttl, etc.) while catching mixed hardcoded+Jinja secrets; extended ANS-001/003/005/006 to quoted booleans, inline key=value args, special-bit modes (4777/2777/1777/0776/0667), and | sudo /bin/bash while ignoring - name: lines.

## 权威参考
- [Red Hat Ansible Official Documentation — Ansible-Lint Rules](https://ansible.readthedocs.io/projects/lint/rules/)
- [Red Hat Ansible Documentation — Using Ansible Vault for Secrets](https://docs.ansible.com/ansible/latest/vault_guide/index.html)
- [OWASP Infrastructure as Code Security Cheat Sheet](https://cheatsheetseries.owasp.org/)
