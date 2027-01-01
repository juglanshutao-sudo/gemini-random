# phpIPAM (config.php) IP 地址管理离线安全配置审计器

- **项目编号**：`phpipam-config-ipam-sec-auditor--gem103a9--p05`
- **所属批次**：`20270102-gem-103a9`（槽位 `P05`）
- **分类**：C（安全审计与实用工程工具）
- **入口文件**：`phpipam_auditor.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1
- **真实需求证据**：是（对应真实工程运维/安全审计痛点）

## 项目简介

面向开源 IPAM 平台 phpIPAM 的离线 config.php 安全加固审计器（CLI + Python 库），覆盖调试模式泄露、明文 HTTP API（$api_allow_unsafe）、弱数据库口令、禁用 MySQL TLS/证书校验、弱 Cookie SameSite、废弃 mcrypt 及硬编码代理凭据共 11 条规则（PHPIPAM-001~011），真实需求源于企业内网 IPAM 凭据泄露与生产误开调试模式等常见运维事故。

## V3 评审修复与复验

依据独立评审（Reviewer-B，MINOR）将 _strip_php_comments 重写为单遍字符级状态机，正确处理单双引号内转义字符及 // /* 注释嵌套边界，3/3 单元测试及新增边界回归测试全部通过。

## 权威参照（≥3）

- [phpIPAM Official Documentation — Installation & config.php](https://phpipam.net/documents/installation/)
- [phpIPAM GitHub Repository — config.dist.php](https://github.com/phpipam/phpipam/blob/master/config.dist.php)
- [OWASP Session Management Cheat Sheet (SameSite & TLS)](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
