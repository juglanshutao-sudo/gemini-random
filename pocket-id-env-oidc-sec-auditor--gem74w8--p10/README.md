# P10 · Pocket ID 自托管 Passkey OIDC (.env) 离线安全审计器

- **项目 ID**：`pocket-id-env-oidc-sec-auditor--gem74w8--p10`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`audit_pocket_id.py`
## 项目简介

针对开源 Passkey-only OIDC 身份提供方 Pocket ID 的离线 .env 安全审计 CLI，检测非 HTTPS PUBLIC_APP_URL（违反 WebAuthn 安全上下文）、弱/短 ENCRYPTION_KEY（<32 字符）、宽泛 TRUST_PROXY=true、开放注册 ALLOW_USER_SIGNUPS=open、远端 PostgreSQL 无密码/弱口令与缺失严格 sslmode（parse_qs 校验）及调试日志泄露。

## 真实需求证据

Pocket ID 作为轻量级自托管 Passkey OIDC 认证中枢，管理全栈下游应用单点登录；错误配置 ENCRYPTION_KEY、TRUST_PROXY 或明文 HTTP PUBLIC_APP_URL 会直接破坏全站身份信任根。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 B 评 PASS_WITH_MINOR：指出 DB_CONNECTION_STRING 协议大小写敏感、sslmode 采用子串匹配易被绕过、远程无密码连接未告警，且 parse_env 单引号与注释处理存在边界瑕疵。
4. **V3（修复与复验）**：统一升级 parse_env，对 DB_CONNECTION_STRING 实施大小写无关协议检测、parse_qs 严格 sslmode 校验与远程无密码告警，自测与回归全部通过（insecure=7, hardened=0）。

## 运行方式

运行 `python3 audit_pocket_id.py --self-test` 或 `python3 audit_pocket_id.py path/to/.env --json`。

## 权威参考资料

- [Pocket ID Official Documentation — Configuration](https://pocket-id.org/docs/configuration/environment-variables)
- [Pocket ID GitHub Repository](https://github.com/pocket-id/pocket-id)
- [W3C WebAuthn Level 2 Specification — Security Considerations](https://www.w3.org/TR/webauthn-2/)
