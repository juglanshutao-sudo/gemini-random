# Zitadel 云原生 IAM 平台 .env 生产安全配置审计器

- **项目编号**：`zitadel-env-iam-sec-auditor--gem47s8--p10`（Batch `20261231-gem-47s8` · P10）
- **类别**：C — 云原生与 HTTP 协议生产安全审计工具（含真实需求证据）
- **入口文件**：`audit_zitadel.py`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

面向云原生 Zitadel IAM 的 .env 安全审计器，核验 32 字节纯 ASCII ZITADEL_MASTERKEY、EXTERNALSECURE、远程 PostgreSQL 应用/管理员双通道 SSL、默认 Password1! 与跨键复用。

## V3 迭代与评审修复

V3 按独立评审补齐 ASCII 主密钥校验、应用与管理员双 SSL 通道独立检测、裸 IPv6 解析与行内注释剥离，自测全过。

## 权威参照

- [Zitadel Docs: Configure Zitadel](https://zitadel.com/docs/self-hosting/manage/configure)
- [Zitadel Docs: Production Checklist](https://zitadel.com/docs/self-hosting/manage/productionchecklist)
- [Zitadel GitHub Repository](https://github.com/zitadel/zitadel)
