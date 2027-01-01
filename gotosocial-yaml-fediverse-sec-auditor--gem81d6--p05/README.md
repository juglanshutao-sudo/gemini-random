# GoToSocial Fediverse 服务器 config.yaml 安全配置审计器

- **项目编号**：`gotosocial-yaml-fediverse-sec-auditor--gem81d6--p05`
- **所属批次**：`20270101-gem-81d6`（槽位 `P05`，类别 `C`）
- **主入口**：`audit_gotosocial.py`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

零依赖兼容（支持 PyYAML 与内置回退解析器）Python CLI 审计器，覆盖 8 条 GoToSocial 核心安全规则（GTS-001~008），检测非 HTTPS 联邦协议、明文公网绑定、远程 Postgres 无 TLS、弱 OIDC 密钥、无审批开放注册及不安全 CORS/管理暴露。

## 真实需求证据

自托管 GoToSocial (ActivityPub Fediverse) 实例在生产部署中常因配置 protocol=http、绑定 0.0.0.0 且未启用 TLS、远程 PostgreSQL 使用 db-tls-mode=disable、弱 OIDC client-secret 或开放无审批注册，导致凭证泄漏与垃圾账号泛滥被全网拉黑（defederation）。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 指出畸形 YAML 未捕获异常、内联列表逗号分割未识别引号及 localhost:5432/[::1]:5432 误报 GTS-003 → V3 全部修复并通过 --test 与专项回归测试（hardened=100, insecure=0/8 findings）。

## 权威参考资料

- [GoToSocial Official Configuration Reference](https://docs.gotosocial.org/en/latest/configuration/general/)
- [GoToSocial Database & TLS Configuration Docs](https://docs.gotosocial.org/en/latest/configuration/database/)
- [OWASP Configuration & Deployment Management Testing](https://owasp.org/www-project-web-security-testing-guide/)
