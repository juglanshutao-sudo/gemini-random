# NocoDB 无代码数据库平台 .env 安全配置审计器

- **项目编号**：`nocodb-env-spreadsheet-db-sec-auditor--gem43n4--p07`（Batch `20261231-gem-43n4` / `P07`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_nocodb.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 NocoDB 的 .env 离线安全审计器，严格解析 NC_AUTH_JWT_SECRET、NC_DB 连接串凭据、NC_REDIS_URL 鉴权、NC_PUBLIC_URL 明文协议及 file:// 危险 URI。

## 真实需求证据

NocoDB 自托管部署中 NC_DB 与 NC_REDIS_URL 支持多种分隔/URI 语法，空密码 Redis（redis://:@host）或弱 JWT 密钥是生产暴露的主要故障点。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现改用 urllib.parse.urlparse 精准识别 redis://:@host 空密码，用精确正则 (?:^|[?&])p=([^&]+) 与 URI 密码检测加固 NC_DB，并支持 file:// 与 export 前缀，--self-test 通过。

## 权威参考（≥3）

- [NocoDB Official Docs: Environment Variables](https://docs.nocodb.com/getting-started/self-hosted/environment-variables/)
- [Redis Security Documentation: ACL & AUTH](https://redis.io/docs/latest/operate/oss_and_stack/management/security/)
- [OWASP JSON Web Token Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
