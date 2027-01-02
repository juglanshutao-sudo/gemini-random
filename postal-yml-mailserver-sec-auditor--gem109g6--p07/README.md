# Postal (postal.yml) 自托管邮件服务器离线安全配置审计器

- **项目 ID**: `postal-yml-mailserver-sec-auditor--gem109g6--p07`
- **批次 / 槽位**: `20270102-gem-109g6` / `P07`
- **类别**: `C` (自托管与协议安全审计)
- **入口文件**: `audit_postal.py`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

面向开源邮件投递平台 Postal 的 `postal.yml` 缩进感知离线安全审计器（7 条规则 PST-001~PST-007），检测明文 HTTP 管理后台、弱 rails.secret_key、非 production 环境、main_db/message_db 弱口令、禁用入站 SMTP TLS、缺失 DKIM 签名私钥及公网明文监听绑定。

## 真实需求证据

Postal 运维社区与官方部署文档反复强调 postal.yml 中 rails.secret_key、双库密码、smtp_server.tls_enabled 与 DKIM signing.private_key_path 误配会直接引发邮件明文传输、伪造投递与后台接管风险。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：改进 _clean_yaml_val 正确处理双引号转义 \" 与单引号 '' 转义、规范化制表符缩进，并在 PST-007 中同步拦截 IPv6 通配绑定 ::。

## 权威参照

- [Postal Mail Server Official Documentation](https://docs.postalserver.io/)
- [Postal GitHub Repository](https://github.com/postalserver/postal)
- [RFC 6376: DomainKeys Identified Mail (DKIM) Signatures](https://datatracker.ietf.org/doc/html/rfc6376)
