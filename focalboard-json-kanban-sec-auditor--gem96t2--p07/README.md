# Focalboard (config.json) 自托管看板离线安全配置审计器

- **项目编号**：`focalboard-json-kanban-sec-auditor--gem96t2--p07`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P07`)
- **类别**：`C` — 真实安全配置审计与协议离线调试器
- **入口文件**：`audit_focalboard.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

面向 mattermost/focalboard config.json 的零依赖离线安全配置审计器：覆盖 9 条规则（FB-001~FB-009），检测非回环 HTTP serverRoot、开放公开共享看板、外网关闭 SSL、遥测上报、数据库弱 TLS（disable/allow/prefer/缺省）与弱密码、Prometheus 全网卡暴露、超长会话及调试日志，内置 JSON 解析保护。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-B（REVISE_REQUIRED）：彻底修复 FB-006 正则将无密码 DSN 端口 :5432 误报为弱密码的严重缺陷（改用 urlparse.password + KV 精确提取），修复 FB-003 域名子串绕过，补全 [::]:、弱 sslmode 及 logging_cfg_json JSON 结构化解析，自测 9/9 规则全命中、0 误报。

## 真实权威参照

- [Focalboard Official Docs: Server Configuration (config.json)](https://www.focalboard.com/guide/admin/)
- [PostgreSQL Official Docs: libpq SSL Modes (verify-full)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
