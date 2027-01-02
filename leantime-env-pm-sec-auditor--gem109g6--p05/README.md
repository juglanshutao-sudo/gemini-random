# Leantime (.env) 开源项目管理平台离线安全配置审计器

- **项目 ID**: `leantime-env-pm-sec-auditor--gem109g6--p05`
- **批次 / 槽位**: `20270102-gem-109g6` / `P05`
- **类别**: `C` (自托管与协议安全审计)
- **入口文件**: `audit_leantime.py`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

面向开源项目管理平台 Leantime 的 `.env` 离线安全配置审计 CLI（8 条规则 LT-001~LT-008），覆盖调试模式、弱会话签名密钥、弱数据库口令、明文/缺协议 LEAN_APP_URL、禁用 Secure Cookie、通配符可信代理、明文 SMTP 及开放自助注册。

## 真实需求证据

Leantime 自托管部署指南与 GitHub Issues 中高频出现生产环境遗留 LEAN_DEBUG=1、默认/短 LEAN_SESSION_PASSWORD、公网明文 HTTP LEAN_APP_URL 与通配符 LEAN_TRUSTED_PROXIES 导致会话劫持与 IP 伪造的真实运维痛点。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：LT-004 补充检测无协议头的 LEAN_APP_URL 并放行 127.0.0.0/8 回环段；LT-006 支持逗号分隔可信代理列表（含 ::/0 与 0.0.0.0）并扩展自测用例。

## 权威参照

- [Leantime Official Documentation: Configuration](https://docs.leantime.io/)
- [Leantime GitHub Repository](https://github.com/Leantime/leantime)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
