# Typebot 自托管对话机器人 .env 安全配置审计器

- **项目 ID**: `typebot-env-chatbot-sec-auditor--gem110h7--p05`
- **批次**: `20270102-gem-110h7`（槽位 `P05`，类别 `C · 真实需求安全审计与工程排障`）
- **入口文件**: `audit_typebot.py`
- **探索研发项目**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

面向开源对话机器人平台 Typebot 自托管部署的零依赖离线 .env 安全审计 CLI（9 条规则 TB-001~TB-009），覆盖 ENCRYPTION_SECRET 熵值、PostgreSQL sslmode 与弱口令、NEXTAUTH_URL/VIEWER HTTPS、开放注册 DISABLE_SIGNUP、S3_SSL 与 SMTP_SECURE；内置自测 10/0 全绿。

## 真实需求证据

真实需求证据：Typebot 官方自托管文档与社区 Issue 频繁出现因 ENCRYPTION_SECRET 长度不足 32 字节、未设 DISABLE_SIGNUP=true 导致公网开放注册、或远端 PostgreSQL/S3 关闭 TLS 引发凭据泄露与启动失败的排障需求。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审修复：实现引号感知的行尾 # 注释剥离；对 S3_ENDPOINT 补齐 scheme 后经 safe_urlparse().hostname 正确识别 IPv6 回环 [::1]；在 TB-004 中对畸形 URL 主动告警并扩充自测用例（10/0 PASS）。

## 权威参照（≥3）

- [Typebot Official Docs: Self-Hosting Configuration & Environment Variables](https://docs.typebot.io/self-hosting/configuration)
- [Typebot GitHub Repository (baptisteArno/typebot.io)](https://github.com/baptisteArno/typebot.io)
- [OWASP: Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)
