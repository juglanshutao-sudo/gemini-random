# Donetick (selfhosted.yaml) 自托管家务协作平台离线安全审计器

- **项目编号**：`donetick-yaml-chore-sec-auditor--gem96t2--p10`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P10`)
- **类别**：`C` — 真实安全配置审计与协议离线调试器
- **入口文件**：`audit_donetick.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

面向 donetick/donetick 自托管部署配置文件 selfhosted.yaml 的零依赖离线安全审计器：覆盖 9 条规则（DT-001~DT-009），检测弱 JWT 密钥、开放公开注册、CORS 通配符、关闭限流、明文弱 DB 密码（含 DSN 内嵌密码）、弱数据库 TLS、非回环 HTTP 回调、硬编码 OAuth2/通知密钥及调试日志。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-B（PASS_WITH_SUGGESTIONS）：修复转义引号注释剥离、以严格正则 ^\$\{[A-Za-z_][A-Za-z0-9_]*\}$ 校验环境变量占位符、补全 database.dsn 内嵌弱密码与 tls=false/sslmode=allow|prefer 检测，自测 9/9 规则全命中、0 误报。

## 真实权威参照

- [Donetick Official Repository & Self-Hosted Configuration](https://github.com/donetick/donetick)
- [Donetick Official Docs: Configuration Reference](https://docs.donetick.com/)
- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/)
