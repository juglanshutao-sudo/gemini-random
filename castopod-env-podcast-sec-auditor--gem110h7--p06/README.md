# Castopod 自托管播客/ActivityPub 平台 .env 安全配置审计器

- **项目 ID**: `castopod-env-podcast-sec-auditor--gem110h7--p06`
- **批次**: `20270102-gem-110h7`（槽位 `P06`，类别 `C · 真实需求安全审计与工程排障`）
- **入口文件**: `audit_castopod.py`
- **探索研发项目**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

面向 Castopod（CodeIgniter 4 + ActivityPub 播客托管平台）的离线 .env 安全配置审计 CLI（9 条规则 CP-001~CP-009），覆盖 CP_ANALYTICS_SALT、ActivityPub HTTPS、CI_ENVIRONMENT 生产模式、MariaDB root/弱口令、Redis AUTH、hex2bin 32 字节加密密钥与 S3/SMTP TLS；自测 9/0 全绿。

## 真实需求证据

真实需求证据：Castopod 自托管管理员常在配置 CodeIgniter encryption.key（hex2bin 前缀与 32 字节长度）、ActivityPub 所需的 HTTPS CP_BASEURL 以及 GDPR 听众 IP 哈希盐值 CP_ANALYTICS_SALT 时出现安全降级或误配。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审修复：升级引号感知注释解析；在 CP-007 中剥离 hex2bin: 前缀并严格校验 ≥64 位合法十六进制（32 字节）与香农熵；在 CP-008 中对畸形 CP_S3_ENDPOINT 主动告警；更新安全自测样本为 64 位 hex（9/0 PASS）。

## 权威参照（≥3）

- [Castopod Official Docs: Install & Environment Configuration](https://docs.castopod.org/main/en/getting-started/install/)
- [Castopod Repository (Ad-Aures/castopod)](https://code.castopod.org/adaures/castopod)
- [CodeIgniter 4 User Guide: Encryption Service (hex2bin key format)](https://codeigniter.com/user_guide/libraries/encryption.html)
