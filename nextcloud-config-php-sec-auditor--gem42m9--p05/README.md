# Nextcloud config.php 安全配置静态审计器

- **项目编号**：`nextcloud-config-php-sec-auditor--gem42m9--p05`（批次 `20261231-gem-42m9` / 槽位 `P05`）
- **分类**：`C` — 真实运维安全与Web协议审计工具
- **入口文件**：`audit_nextcloud.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目简介

针对自托管 Nextcloud 生产实例的 config.php 静态安全审计 CLI，检测通配 trusted_domains、debug=true、明文 HTTP、SSRF、硬编码凭证等高危项；V3 重构单遍字符串感知注释剥离器。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #2 MAJOR 意见重构单遍状态机 strip_php_comments（避免字符串内 /* */ 误删后续键），新增 overwrite.cli.url 明文 HTTP（NC-008）与非 SQLite 空密码（NC-009）检测及回归测试。

## 权威参考资料

- [Nextcloud Admin Manual — Config.php Parameters](https://docs.nextcloud.com/server/latest/admin_manual/configuration_server/config_sample_php_parameters.html)
- [Nextcloud Security & Hardening Guidance](https://docs.nextcloud.com/server/latest/admin_manual/installation/harden_server.html)
- [OWASP Configuration & Deployment Management Testing](https://owasp.org/www-project-web-security-testing-guide/)
