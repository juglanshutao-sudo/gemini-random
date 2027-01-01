# Borgmatic (config.yaml) 自动化备份安全与可靠性审计器

- **项目编号**：`borgmatic-yaml-backup-sec-auditor--gem103a9--p06`
- **所属批次**：`20270102-gem-103a9`（槽位 `P06`）
- **分类**：C（安全审计与实用工程工具）
- **入口文件**：`borgmatic_auditor.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1
- **真实需求证据**：是（对应真实工程运维/安全审计痛点）

## 项目简介

面向 BorgBackup 自动化编排工具 Borgmatic 的离线 YAML 配置安全审计器，兼容传统分节与 Borgmatic ≥1.8 扁平格式，检测明文 encryption_passphrase、禁用 SSH 主机密钥校验、静默未加密仓库替换、缺失保留策略与一致性校验以及高危 Shell 钩子命令（BORG-000~010），真实需求对应生产备份凭据明文入库与静默坏档风险。

## V3 评审修复与复验

依据独立评审（Reviewer-B，MINOR）扩展 BORG-009 钩子检测以同时支持字符串格式钩子与 Borgmatic ≥1.8 的 commands: [{run: [...]}] 列表结构，3/3 单元测试及新版钩子回归测试全部通过。

## 权威参照（≥3）

- [Borgmatic Official Configuration Reference](https://torsion.org/borgmatic/docs/reference/configuration/)
- [BorgBackup Official Documentation — Security & Encryption](https://borgbackup.readthedocs.io/en/stable/internals/security.html)
- [CISA Ransomware Guide — Offline & Immutable Backup Hardening](https://www.cisa.gov/stopransomware/ransomware-guide)
