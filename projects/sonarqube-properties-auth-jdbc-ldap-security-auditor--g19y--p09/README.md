# SonarQube sonar.properties 强制认证、JDBC/LDAP 加密与绑定暴露安全审计器

- **槽位 / 批次**: `P09` / `20261230-g19y`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线扫描 SonarQube sonar.properties 配置，检测 sonar.forceAuthentication=false、弱/短 sonar.auth.jwtBase64Hs256Secret、明文 sonar.jdbc.password / ldap.bindPassword、JDBC URL 内联密码、无 StartTLS 的明文 ldap://、通配 host 绑定与 HTTP serverBaseURL，输出 SARIF 2.1.0。

## 核心机制

遵循 Java Properties 语法（支持 `=`、`:` 与空白分隔符及 `#`/`!` 注释），正确放行官方 `{aes}`/`{aes-gcm}` 加密密文与 `${ENV_VAR}` 占位符，同时结合 ipaddress 拦截 IPv4-mapped IPv6 通配绑定。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，修复 `{aes-gcm}` 加密口令误报并封堵空白分隔符（`sonar.forceAuthentication false`）、JDBC URL 内联口令、明文 `ldap://` 无 StartTLS 与 `::ffff:0.0.0.0` 绕过，加固配置零误报。

## V2 独立对抗评审整改摘要

- 修复 `{aes-gcm}` 官方加密格式误报并收紧 `${ENV_VAR}` 大写环境变量匹配。
- 支持 Java Properties 空白/冒号分隔符，新增 JDBC URL 内联密码与明文 LDAP 缺失 StartTLS 规则。

## 公开可核验需求证据

- https://www.sentinelone.com/vulnerability-database/cve-2025-59844/
- https://feedly.com/cve/vendors/sonarsource
- https://nvd.nist.gov/vuln/detail/CVE-2024-47911
- https://github.com/wolfi-dev/advisories/blob/main/sonarqube.advisories.yaml

## 参考项目与文献

- https://docs.sonarsource.com/sonarqube-server/2026.1/server-installation/system-properties/common-properties
- https://docs.sonarsource.com/sonarqube-server/instance-administration/system-functions/security
- https://docs.sonarsource.com/sonarqube-server/2025.1/instance-administration/encrypting-settings
- https://docs.sonarsource.com/sonarqube-server/9.8/setup-and-upgrade/configure-and-operate-a-server/operating-the-server
