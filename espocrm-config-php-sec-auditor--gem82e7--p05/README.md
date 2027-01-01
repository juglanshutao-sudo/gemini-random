# EspoCRM config.php 离线安全配置审计器

- **项目编号**：`espocrm-config-php-sec-auditor--gem82e7--p05`
- **所属批次**：`20270101-gem-82e7`（槽位 `P05`，类别 `C`）
- **入口文件**：`audit_espocrm.py`
- **独立评审人数**：1
- **真实需求证据**：EspoCRM 官方服务器安全加固文档与 GitHub Issues 中长期存在因误配 siteUrl、DEBUG 日志、弱 cryptKey 与无限期 authTokenLifetime 导致的凭据泄露与会话劫持问题。

## 简介

针对自托管 EspoCRM 生产实例 config.php 的离线静态安全审计工具（10 条规则 ESPO-001~010），覆盖明文 HTTP siteUrl、弱 passwordSalt/cryptKey、数据库弱口令、DEBUG 日志泄露、缓存/受限模式、Token 生命周期及明文 ws://。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 检出严重缺陷：扁平解析器会导致 smtp.password 覆盖 database.password 且不支持转义引号 → V3 已重写为栈式嵌套 PHP 数组解析器（保留 database.password / logger.level 点分路径并正确解码转义引号），新增对抗用例复验 10/10 检出与 hardened=100 分全通过。

## 参考资料

- [EspoCRM Documentation — Server Configuration & Security](https://docs.espocrm.com/administration/server-configuration/)
- [EspoCRM GitHub Repository](https://github.com/espocrm/espocrm)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
