# Vaultwarden .env 密码管理器安全配置审计器

- **项目 ID**：`vaultwarden-env-passmgr-sec-auditor--gem41k8--p05`
- **批次**：`20261231-gem-41k8`（槽位 `P05`）
- **分类**：C — 真实需求安全审计与协议诊断工具
- **入口文件**：`audit_vaultwarden.py`
- **独立评审数**：1
## 简介

针对自托管 Vaultwarden 的 .env 静态安全审计 CLI，检测明文/旧版 Argon2i/2d ADMIN_TOKEN、默认开放注册 SIGNUPS_ALLOWED、明文 http DOMAIN、非回环绑定、明文 SMTP 密码与密码提示泄露。

## 真实需求证据

Vaultwarden 官方 Wiki 与 GitHub 安全议题持续强调明文 ADMIN_TOKEN（需迁移至 Argon2id PHC 哈希）及默认开启 SIGNUPS_ALLOWED=true 是自托管密码库最常见的生产暴露面。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `audit_vaultwarden.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审给出 MINOR 建议；V3 将 VW-001 细化为区分 Argon2id 与旧版 Argon2i/2d，并兼容 ADMIN_TOKEN_FILE / SMTP_PASSWORD_FILE Docker Secrets 模式，--self-test 2/2 通过。

## 权威参照

- [Vaultwarden Wiki — Enabling admin page (Argon2id)](https://github.com/dani-garcia/vaultwarden/wiki/Enabling-admin-page)
- [Vaultwarden Wiki — Configuration overview](https://github.com/dani-garcia/vaultwarden/wiki/Configuration-overview)
- [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
