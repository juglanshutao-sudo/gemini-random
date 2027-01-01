# AzuraCast (azuracast.env) 自托管网络电台安全配置审计器

- **项目 ID**：`azuracast-env-radio-sec-auditor--gem95s1--p07`
- **批次号**：`20270101-gem-95s1`（槽位 `P07`）
- **类别**：`C` — 安全配置审计与协议离线安全调试器
- **入口文件**：`audit_azuracast.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

纯离线 Python CLI 审计工具，面向 azuracast.env 执行 AZ-001 至 AZ-008 共 8 项安全基线审计，V3 支持 export 前缀与行内注释剥离、对已同时启用强 REDIS_PASSWORD 与 REDIS_TLS=true 的外部 Redis 实例豁免误报，并校验无效/倒置端口范围，自测漏洞配置 8 项/0 分，加固配置 0 项/100 分。

## 真实需求证据

自托管 AzuraCast 广播台常因保留默认数据库口令 azur4c457、将容器 SFTP 绑定至宿主机 22 端口、开启 Xdebug/Profiling 或开放过宽自动端口段而暴露公网攻击面。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-A（NEEDS_FIX）：V3 修复 export 前缀与行内注释解析、消除已加固外部 Redis（强密码+TLS）误报，并为 AZ-008 补齐倒置/越界端口检测，自测全量通过。

## 权威参照（≥ 3 项）

- [AzuraCast Official Documentation: Docker Environment Variables](https://www.azuracast.com/docs/administration/docker/)
- [AzuraCast Security & Port Configuration Guide](https://www.azuracast.com/docs/getting-started/installation/docker/)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
