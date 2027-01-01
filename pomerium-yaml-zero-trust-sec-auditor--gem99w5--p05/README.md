# Pomerium (config.yaml) 零信任身份代理离线安全审计器

- **项目 ID**：`pomerium-yaml-zero-trust-sec-auditor--gem99w5--p05`
- **批次 / 槽位**：`20270102-gem-99w5` / `P05`
- **类别**：C（工程安全审计与离线调试）
- **入口文件**：`pomerium_audit.py`
- **配额属性**：探索研发=否 · 真实需求证据=是 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

零依赖 Python CLI 离线审计 Pomerium 零信任代理 config.yaml，覆盖 TLS 验证禁用、不安全共享密钥/Cookie 密钥、通配符身份策略、SameSite 与明文上游等 10 项高危配置。

## V3 评审修复与验证记录

应用 Reviewer-B 评审修复：在 `strip_comment()` 中支持转义引号，收紧 `ENV_PLACEHOLDER_RE`、补齐 IPv6 `[::]` 与 `cookie_same_site` 检测；自测输出 `POMERIUM_SELF_TEST_PASS: insecure_findings=10, secure_findings=0`。

## 真实权威参照

- [Pomerium Official Documentation: Configuration Reference](https://www.pomerium.com/docs/reference/)
- [Pomerium Security Architecture & Zero Trust Model](https://www.pomerium.com/docs/overview/architecture)
- [NIST SP 800-207: Zero Trust Architecture](https://csrc.nist.gov/publications/detail/sp/800-207/final)
