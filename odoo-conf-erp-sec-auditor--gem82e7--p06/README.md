# Odoo ERP odoo.conf 离线安全配置审计器

- **项目编号**：`odoo-conf-erp-sec-auditor--gem82e7--p06`
- **所属批次**：`20270101-gem-82e7`（槽位 `P06`，类别 `C`）
- **入口文件**：`audit_odoo.py`
- **独立评审人数**：1
- **真实需求证据**：Odoo 官方安全部署指南与真实攻防案例中，默认开启 list_db、明文 admin_passwd 与未配置 dbfilter 是公网 Odoo 实例最常见的未授权数据库接管风险。

## 简介

面向 Odoo ERP 生产部署 odoo.conf 的离线安全审计工具（10 条规则 ODOO-001~010），检查 admin_passwd 是否缺失/弱口令/明文未哈希（$pbkdf2-sha512$）、list_db 暴露、proxy_mode、全网卡绑定、弱 db_password、通配 dbfilter、调试日志及 Worker 资源上限。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 检出引号内含 ' # ' 被截断以及无空格分号注释处理缺陷 → V3 已调整为先解析带引号字符串再剥离行内注释，并补充带引号密码与紧邻分号注释对抗单测，全量复验通过（hardened=100）。

## 参考资料

- [Odoo Official Documentation — Deploying Odoo & Security](https://www.odoo.com/documentation/18.0/administration/on_premise/deploy.html)
- [Odoo GitHub Repository](https://github.com/odoo/odoo)
- [CIS / OWASP Configuration Hardening Guidelines](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
