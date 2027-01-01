# Mautic (.env) 开源营销自动化平台离线安全配置审计器

- **批次编号**：`20270102-gem-102z8`（`P10` / `gem102z8`）
- **项目目录**：`mautic-env-marketing-sec-auditor--gem102z8--p10`
- **分类**：`C` — 真实需求安全审计与工程工具
- **入口文件**：`audit_mautic.py`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

纯 Python 标准库离线 .env 安全审计器，面向 Mautic 5+ 环境变量规范覆盖 13 类核心风险（含 URL 端口精确解析、IPv6 全通信任代理 ::/0 检测、多重 sslmode 核查、独立弱库密码判定与调试模式告警）。

## 真实需求证据

真实 Martech 运维安全需求：Mautic 持有大量客户 PII（姓名、邮箱、行为画像），其 .env 若配置 APP_DEBUG=1、MAUTIC_TRUSTED_PROXIES=0.0.0.0/0 或 ::/0、未加密 SMTP 25 端口、明文/弱数据库密码或禁用 TLS 校验，极易引发账户接管与客户数据泄露。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-B）改用 urlparse(mailer).port == 25 替代脆弱字符串匹配，将 ::/0 纳入 MAUTIC_TRUSTED_PROXIES 检测，检查全部 sslmode 参数，并将 MAUTIC_DB_PASSWORD 弱密码检查改为独立 if 分支避免被空密码分支遮蔽。复验自测 PASS（insecure_findings=13, hardened_score=100）。

## 运行与复验方式

```bash
python3 audit_mautic.py --self-test
```

## 权威参照（References）

- [Mautic Official Documentation — Configuration & Environment Variables](https://docs.mautic.org/en/5.x/configuration/settings.html)
- [Symfony Security Best Practices — Trusted Proxies & APP_DEBUG](https://symfony.com/doc/current/deployment/proxies.html)
- [OWASP Top 10 (2021) — A05 Security Misconfiguration](https://owasp.org/Top10/A05_2021-Security_Misconfiguration/)
