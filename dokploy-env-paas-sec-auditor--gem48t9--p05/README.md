# Dokploy 自托管 PaaS 平台 .env 生产安全配置审计器

- **项目编号**：`dokploy-env-paas-sec-auditor--gem48t9--p05`（Batch 48 / `20261231-gem-48t9` / `P05`）
- **类别**：C. 真实需求安全审计与协议调试工具
- **入口文件**：`audit_dokploy.py`
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1

## 项目简介

面向自托管 Dokploy PaaS 生产环境的静态 .env 安全审计器，覆盖数据库/Redis 弱口令与明文传输、Better-Auth/JWT 密钥熵、公开注册与裸 IPv6 绑定风险。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #2 修复：重写引号感知的 parse_env_text 解决 # 截断与转义引号问题、修复空 BETTER_AUTH_SECRET 阻塞 JWT_SECRET 回退及 URL 密码 unquote，自测全过。

## 真实权威参照

- [Dokploy Official Documentation: Installation & Env](https://docs.dokploy.com/docs/core/installation)
- [Dokploy GitHub Repository](https://github.com/Dokploy/dokploy)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
