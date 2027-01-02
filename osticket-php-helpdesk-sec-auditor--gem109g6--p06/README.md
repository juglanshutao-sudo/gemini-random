# osTicket (ost-config.php) 工单系统离线安全配置审计器

- **项目 ID**: `osticket-php-helpdesk-sec-auditor--gem109g6--p06`
- **批次 / 槽位**: `20270102-gem-109g6` / `P06`
- **类别**: `C` (自托管与协议安全审计)
- **入口文件**: `audit_osticket.py`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

内置状态机 PHP 注释剥离器的 osTicket `ost-config.php` 离线安全审计器（8 条规则 OST-001~OST-008），检测模板占位符 SECRET_SALT、弱 DBPASS、root 数据库账户、远程 MySQL 无 TLS、PHP display_errors 泄露、通配符 TRUSTED_PROXIES 与未关闭安装器标志。

## 真实需求证据

osTicket 社区与安全加固清单中持续出现升级/迁移后遗留 OSTINSTALLED=FALSE、模板占位符 %CONFIG-SIRNM、开启 ini_set('display_errors','1') 及使用 root 连接远程无 TLS MySQL 的高频误配风险。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：define()/ini_set() 改为大小写不敏感并解码转义字符；多条 ini_set 以最后一条生效并覆盖 stderr/stdout/yes；DBHOST 主机提取兼容 IPv6 (::1)；TRUSTED_PROXIES 支持逗号列表检查。

## 权威参照

- [osTicket Official Documentation](https://docs.osticket.com/)
- [osTicket GitHub Repository](https://github.com/osTicket/osTicket)
- [OWASP PHP Configuration Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/PHP_Configuration_Cheat_Sheet.html)
