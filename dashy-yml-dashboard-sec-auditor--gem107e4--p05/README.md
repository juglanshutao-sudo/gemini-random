# Dashy conf.yml 自托管仪表盘配置安全审计器

- **项目 ID**：`dashy-yml-dashboard-sec-auditor--gem107e4--p05`
- **批次 / 槽位**：`20270102-gem-107e4` / `P05`
- **类别**：`C`（实用工程安全审计与工具）
- **入口文件**：`dashy_audit.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

面向自托管 Dashy `conf.yml` 的离线静态安全审计 CLI（12 条规则 DASHY-001~012 + YAML 语法守护），检测公网无认证、空用户列表、浏览器写配置、弱哈希、明文 OIDC Secret、URL 凭据与敏感请求头泄露。

## 真实需求证据

自托管运维社区（r/selfhosted 与 Dashy 官方文档）长期高频反馈将 Dashy 暴露公网时因 `allowConfigEdit: true`、`enableGuestAccess: true`、明文密码、弱默认 SHA-256 哈希及 `statusCheckHeaders` 泄露 API Token 导致仪表盘与内网凭据被接管。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A 修复：修复整数 YAML header key `str(hk).lower()` 崩溃、统一 URL 协议大小写折叠、支持字符串布尔 `_is_truthy`、空 `users: []` 触发 DASHY-002、空字符串明文 `password` 检测、扩展 URL 凭据协议正则及 `yaml.YAMLError` 优雅捕获；自测全过。

## 权威参照（References）

- [Dashy Official Docs: Authentication & Security](https://dashy.to/docs/authentication/)
- [Dashy GitHub Repository (Lissy93/dashy)](https://github.com/Lissy93/dashy)
- [OWASP Cheat Sheet Series: Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
