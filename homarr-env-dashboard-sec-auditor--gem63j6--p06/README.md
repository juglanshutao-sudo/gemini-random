# Homarr 1.x 自托管仪表板 .env 安全配置审计器

- **项目 ID**：`homarr-env-dashboard-sec-auditor--gem63j6--p06`
- **所属批次**：`20261231-gem-63j6`（槽位 `P06`）
- **类别**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_homarr.py`
- **独立评审人数**：1

## 项目简介

面向 Homarr 1.x 自托管仪表板的离线 .env 安全配置审计 CLI，检测 10 类配置风险（HMR-001~010：64-hex SECRET_ENCRYPTION_KEY 弱熵/全零、NODE_TLS_REJECT_UNAUTHORIZED=0、远程 DB_URL 无 TLS/弱密码、外部 Redis 无密码、OIDC/LDAP 弱密钥与明文协议、NEXTAUTH_URL/AUTH_URL 明文 HTTP 及畸形 URI）。--self-test 实测 bad_score=0（10/10 检出）、good_score=100。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 B 评 REQUEST_CHANGES：指出 parse_env 引号值后行内注释问题、数据库/OIDC/LDAP/HTTP 协议头大小写敏感，以及 3 处 except ValueError: pass 静默吞掉畸形 URL 错误。
- **V3**：已升级引号感知 parse_env、全部协议判断改为大小写不敏感，并将 3 处静默异常处理改为显式 MEDIUM 畸形 URI 告警（HMR-007/008/010），--self-test 复验 PASS。

## 参考资料

- [Homarr Official Documentation — Environment Variables](https://homarr.dev/docs/getting-started/installation/#environment-variables)
- [Homarr GitHub Repository — homarr-labs/homarr](https://github.com/homarr-labs/homarr)
- [OWASP Cheat Sheet Series — Transport Layer Security](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
