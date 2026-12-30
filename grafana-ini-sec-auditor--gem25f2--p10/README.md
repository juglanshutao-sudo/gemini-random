# Grafana（grafana.ini）配置安全审计 CLI (`grafana-ini-sec-auditor--gem25f2--p10`)

- **批次**：`20261230-gem-25f2`（槽位 `P10`）
- **类别**：`C` — 开发者安全审计与工程工具
- **入口文件**：`grafana_auditor.py`
- **独立评审人数**：1 名
- **真实需求证据**：自托管 Grafana 监控平台屡次因开启匿名高权访问、关闭 HTML 净化或保留默认口令导致内网数据泄露与接管的真实安全治理需求。

## 简介
静态审计 Grafana grafana.ini 的 8 类安全配置缺陷：匿名 Admin/Editor 越权、公开注册 allow_sign_up、弱 Cookie 安全属性、disable_sanitize_html 存储型 XSS、明文 HTTP 与弱/默认 admin_password。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：应用 V2 评审 #2 建议：修正 GRAF-001 报告行号，使其精确指向 org_role 所在行并通过全部 8 条规则自检。

## 参考资料
- [Configure Grafana (grafana.ini) — Grafana Labs](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/)
- [Grafana Security Hardening Best Practices](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/)
- [OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
