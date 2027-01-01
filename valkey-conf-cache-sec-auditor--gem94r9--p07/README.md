# Valkey (valkey.conf) 内存数据库安全配置审计器

- **项目 ID**：`valkey-conf-cache-sec-auditor--gem94r9--p07`
- **批次**：`20270101-gem-94r9`（槽位 `P07` / 分类 `C - 安全配置审计与协议离线安全调试器`）
- **入口文件**：`audit_valkey.py`
- **独立评审数**：1 名
- **真实需求证据**：Linux 基金会主导的 Valkey 成为 Redis 协议生态主流替代方案，迁移过程中的 valkey.conf 常遗留无鉴权 default nopass、未关闭明文端口及远程 DEBUG/MODULE/CONFIG 命令暴露问题。

## 项目简介

解析 valkey.conf 指令与多行 ACL/rename-command 规则，执行 12 项 CWE 映射安全审计（通配绑定、protected-mode、nopass 启用的 ACL 用户绕过检测、requirepass≥20 位、TLS 端口与证书私钥完整性、弱协议、远程危险命令与精确空串禁用校验）。

## V3 评审修复与复验记录

响应 Reviewer-B 评审修复：修复 VK-003 存在其他密码用户时漏检启用态 nopass 用户（如 default on nopass）的绕过缺陷，补齐 VK-005 证书/私钥校验、VK-004 20 字符下限、VK-008 TLSv1/SSLv2 词元匹配与 VK-012 空串禁用判断，边缘测试与自测全通过。

## 权威参照

- [Valkey Official Documentation: Security](https://valkey.io/topics/security/)
- [Valkey Official Documentation: Access Control Lists (ACL)](https://valkey.io/topics/acl/)
- [MITRE CWE-306: Missing Authentication for Critical Function](https://cwe.mitre.org/data/definitions/306.html)
