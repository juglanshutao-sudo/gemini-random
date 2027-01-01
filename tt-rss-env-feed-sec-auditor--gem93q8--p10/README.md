# Tiny Tiny RSS (TT-RSS) .env 自托管订阅源离线安全配置审计器

- **项目编号**：`tt-rss-env-feed-sec-auditor--gem93q8--p10`（批次 `20270101-gem-93q8` / 槽位 `P10`）
- **类别**：`C` — 真实运维安全配置审计与协议调试器
- **入口文件**：`audit_ttrss.py`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

面向 Tiny Tiny RSS Docker .env 的离线安全审计工具（12 项规则：PostgreSQL 密码、SELF_URL_PATH HTTPS/回环检测、HTTP_PORT 监听边界、单用户模式、SSRF 防护、会话过期、root UID 与凭据加密密钥），自测不安全样例 0 分（11 项告警）、加固样例 100 分。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：修复 Reviewer B 指出的 5 项边界：TTRSS-04 识别 IPv6 通配 [::]:port 与 :port、TTRSS-03 识别 ::1、parse_env 检测未闭合引号/尾随垃圾并修复 \n/\t 转义、TTRSS-07 精确报告触发键名、TTRSS-12 支持 off 值。

## 真实权威参照

- [Tiny Tiny RSS Official Installation & Docker Configuration Guide](https://tt-rss.org/wiki/InstallationNotes/)
- [Tiny Tiny RSS Official Git Repository (tt-rss-docker)](https://git.tt-rss.org/fox/ttrss-docker-compose)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
