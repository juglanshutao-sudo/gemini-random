# Keycloak (keycloak.conf) 身份认证安全配置审计器

- **项目编号**：`keycloak-conf-iam-sec-auditor--gem35d2--p05`
- **批次与槽位**：`20261231-gem-35d2` / `P05`（类别 C：真实需求安全配置审计与协议调试工具）
- **入口文件**：`keycloak_auditor.py`
- **独立评审份数**：1
## 摘要

针对生产环境 Keycloak 身份服务器 keycloak.conf 的静态安全审计器，覆盖明文 HTTP、hostname-strict 放宽、硬编码/回退密钥、代理头风险、未隔离指标端口与弱 TLS 协议。

## 真实需求证据

Keycloak 官方生产加固文档与 OWASP IAM 指南多次强调 hostname-strict=false、明文 db-password 与未隔离管理端口是企业 SSO 部署的常见高危误配。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #2 检出 1 个 MAJOR（引号内值后跟行内注释导致误报 KC-004）与 2 个 MINOR（${VAR:-fallback} 绕过、缺少 keystore 密码规则）。
- **V3**：重构引号感知解析器 strip_value、收紧 ENV_REF_RE 禁止默认回退值、新增 keystore/truststore 密码检查并通过 V3 --self-test 2/2。

## 权威参照

- [Keycloak Server Guide — Configuring Hostname & TLS](https://www.keycloak.org/server/hostname)
- [Keycloak Server Guide — All Configuration Options](https://www.keycloak.org/server/all-config)
- [OWASP — Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
