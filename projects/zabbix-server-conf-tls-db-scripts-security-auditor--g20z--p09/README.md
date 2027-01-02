# Zabbix Server zabbix_server.conf 权限、全局脚本、数据库 TLS 与 OpenSSL 套件审计器

- **槽位 / 批次**: `P09` / `20261230-g20z`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计 Zabbix Server zabbix_server.conf 配置，检测 AllowRoot=1、EnableGlobalScripts=1、空/弱 DBPassword（自动识别 Vault 托管豁免）、硬编码 VaultToken、缺失 DBTLSConnect、逗号分隔多地址 ListenIP 中的通配暴露、OpenSSL 弱加密套件（含 ADH/AECDH）与不安全 AlertScriptsPath，输出 Text/JSON/SARIF 2.1.0。

## 核心机制

实现大小写不敏感键解析、行内 # 注释剥离与 OpenSSL 冒号分词器（自动跳过 !/- 否定词元），在拦截 ADH/RC4/MD5 弱套件的同时彻底消除 HIGH:!aNULL:!MD5:!RC4 加固配置的误报。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，修复 OpenSSL 否定词元 !RC4:!MD5 误报，精准识别 allowroot 小写与行内注释、逗号多值 ListenIP 含 ::ffff:0.0.0.0、无 Vault 空 DBPassword、硬编码 VaultToken、ADH 套件与 /tmp AlertScriptsPath。

## V2 独立对抗评审整改摘要

- 实现大小写不敏感键匹配、行内 # 注释剥离与逗号分隔 ListenIP 的 ipaddress 通配检测。
- 按冒号拆分 TLSCipherAll 并跳过 !/- 否定词元以消除 !RC4:!MD5 误报，新增 ADH/AECDH、无 Vault 空 DBPassword、VaultToken 与 /tmp AlertScriptsPath 规则。

## 公开可核验需求证据

- https://nvd.nist.gov/vuln/detail/CVE-2024-42327
- https://support.zabbix.com/browse/ZBX-25623
- https://www.cve.org/CVERecord?id=CVE-2024-36465
- https://www.sentinelone.com/vulnerability-database/cve-2024-22120/

## 参考项目与文献

- https://www.zabbix.com/documentation/7.4/en/manual/appendix/config/zabbix_server
- https://www.zabbix.com/documentation/7.4/en/manual/encryption
- https://www.zabbix.com/documentation/7.0/en/manual/best_practices/security/access_control
- https://www.zabbix.com/documentation/7.2/en/manual/best_practices/security
