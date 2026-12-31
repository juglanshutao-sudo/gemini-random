# Ghostfolio .env 自托管资产管理平台零依赖安全审计器

- **项目编号**：`ghostfolio-env-wealth-sec-auditor--gem65m8--p05`
- **所属批次**：`20261231-gem-65m8`（槽位 `P05`）
- **类别**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_ghostfolio.py`
- **独立评审数**：1

## 项目简介

针对开源自托管个人资产管理平台 Ghostfolio 的 .env 零依赖静态安全审计 CLI 工具，覆盖 ACCESS_TOKEN_SALT、JWT_SECRET_KEY 默认/弱密钥、DATABASE_URL 明文连接与 sslmode、REDIS_PASSWORD 缺失、ENABLE_FEATURE_SOCIAL_LOGIN 开放注册及公网 HOST 绑定等 9 项安全规则。

## 真实需求证据

自托管财富追踪平台 Ghostfolio 在 GitHub Issues 与自托管社区中常因直接复制示例 docker-compose.yml 导致 ACCESS_TOKEN_SALT/JWT_SECRET_KEY 使用默认弱值、Redis 无密码暴露及 PostgreSQL 未启用 TLS，亟需离线零依赖部署前审计脚本。

## 实测验证结果

--self-test PASS（bad_findings=9, good_findings=0）；零第三方依赖。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS：核验 9 条安全规则覆盖 Ghostfolio 高危误配，--self-test 实测 bad_findings=9、good_findings=0，CLI 退出码与 JSON 输出规范。
- **V3**：复跑 python3 audit_ghostfolio.py --self-test 全通过（bad_findings=9, good_findings=0），补充 README 使用示例。

## 参考资料

- [Ghostfolio Official Repository & Self-Hosting Docker Compose Guide](https://github.com/ghostfolio/ghostfolio)
- [Ghostfolio Documentation — Environment Variables Reference](https://ghostfol.io/en/start)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
