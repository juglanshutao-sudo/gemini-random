# ArchiveBox .env 自托管网页归档配置安全审计器

- **批次与槽位**：`20270101-gem-76y1` / `P05`
- **类别**：C（自托管与DevSecOps配置安全审计）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

离线扫描 ArchiveBox 环境变量配置的 Python 安全审计器（ABX-001~ABX-013），覆盖弱 SECRET_KEY、公开快照、Chrome 沙箱关闭、反代头认证绕过、CSRF 明文源与数据库 TLS 校验。

## 真实需求证据

ArchiveBox 官方文档与社区部署中常见 PUBLIC_INDEX/PUBLIC_SNAPSHOTS 误开、CHROME_SANDBOX=False、REVERSE_PROXY_USER_HEADER 未配合白名单导致认证绕过以及远程 PostgreSQL 缺少 sslmode 强校验等高危配置风险。

## 验证与复验结果

audit_archivebox.py --self-test PASS（insecure=11, hardened=0, malformed=2），且 V3 回归测试确认 REVERSE_PROXY_USER_HEADER=False 零误报、evil-localhost.com 与 sslmode=prefer 准确拦截。

## V3 独立评审修复记录

响应独立评审 NEEDS_FIX：(1) ABX-009 排除显式假值字面量（false/0/no/off/none）消除误报；(2) ABX-008 改用 urlparse 精确校验 hostname 防止 evil-localhost.com 绕过；(3) ABX-011 改用 parse_qs 强制要求 sslmode∈{require,verify-ca,verify-full}。

## 权威参照（≥3）

- [ArchiveBox Official Configuration & Security Docs](https://github.com/ArchiveBox/ArchiveBox/wiki/Configuration)
- [Django Deployment Security Checklist (ALLOWED_HOSTS / CSRF)](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [OWASP Configuration & Secret Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
