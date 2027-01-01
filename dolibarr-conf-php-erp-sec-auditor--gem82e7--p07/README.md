# Dolibarr ERP/CRM conf.php 离线安全配置审计器

- **项目编号**：`dolibarr-conf-php-erp-sec-auditor--gem82e7--p07`
- **所属批次**：`20270101-gem-82e7`（槽位 `P07`，类别 `C`）
- **入口文件**：`audit_dolibarr.py`
- **独立评审人数**：1
- **真实需求证据**：Dolibarr 官方安全指南及多起公开 CVE 缓解通告强调生产环境必须关闭开发调试、启用 CSRF 校验并收紧 dolibarr_main_restrict_os_commands 防止命令注入扩大。

## 简介

针对 Dolibarr ERP/CRM 核心配置文件 conf.php 的离线安全审计器（8 条规则 DOLI-001~008），核查开发模式 dolibarr_main_prod、强制 HTTPS、明文 URL Root、弱数据库口令、低熵 unique_id、CSRF 关闭标志、OS 命令白名单与不安全 http 认证模式。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 检出 DOLI-008 未对逗号分隔项去空格、DOLI-006 漏报非 0/false 真值（如 '2'）及转义引号问题 → V3 已全面修复并新增对抗自测，复验 8/8 规则与 hardened=100 全通过。

## 参考资料

- [Dolibarr Wiki — Security Hardening Guide](https://wiki.dolibarr.org/index.php/Security)
- [Dolibarr GitHub Repository](https://github.com/Dolibarr/dolibarr)
- [OWASP Cross-Site Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
