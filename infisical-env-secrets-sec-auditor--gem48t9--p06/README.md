# Infisical 开源密钥管理平台 .env 生产安全配置审计器

- **项目编号**：`infisical-env-secrets-sec-auditor--gem48t9--p06`（Batch 48 / `20261231-gem-48t9` / `P06`）
- **类别**：C. 真实需求安全审计与协议调试工具
- **入口文件**：`audit_infisical.py`
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1

## 项目简介

面向自托管 Infisical 密钥管理平台的 .env 安全审计器，校验 ENCRYPTION_KEY/AUTH_SECRET 熵值与示例默认密钥、HTTPS_ENABLED、DB/Redis TLS 与邀请/注册暴露面。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #2 修复：升级引号感知 .env 解析器、对齐 HTTPS_ENABLED 文档说明并对 URL 密码执行 unquote，10 条规则自测全过。

## 真实权威参照

- [Infisical Docs: Self-Hosting Environment Variables](https://infisical.com/docs/self-hosting/configuration/envars)
- [Infisical GitHub Repository](https://github.com/Infisical/infisical)
- [NIST SP 800-57 Key Management Recommendations](https://csrc.nist.gov/publications/detail/sp/800-57-part-1/rev-5/final)
