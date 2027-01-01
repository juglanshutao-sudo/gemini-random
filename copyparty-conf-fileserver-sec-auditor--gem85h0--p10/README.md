# copyparty `copyparty.conf` 文件服务器安全审计器

- **项目编号**：`P10` / `copyparty-conf-fileserver-sec-auditor--gem85h0--p10`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`C`（真实需求安全/工程工具）
- **入口文件**：`copyparty_conf_auditor.py`
- **独立评审数**：1

## 简介

面向轻量自托管文件服务器 copyparty 的 `copyparty.conf` 离线安全审计工具，覆盖 8 条规则（CP001–CP008）：匿名通配符写/删权限、弱口令与畸形 `+` 哈希、明文口令存储、无 TLS/无效 rproxy 暴露、rproxy=-1 XFF 欺骗、全局与卷级 dotfiles 暴露、不安全 HTML 注入与写配额缺失。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-B 意见：仅剥离行首或空白后的 `#` 注释（避免截断含 `#` 密码）、CP004 仅当 rproxy>=1 才视为 TLS 代理、CP002 校验 `+` 哈希最小长度、CP006 补充卷级 flags 的 dotfiles 检测；复测 vuln_findings=9, hardened_score=100。

## 权威参照

- [copyparty GitHub Repository — Configuration & Security](https://github.com/9001/copyparty)
- [copyparty Reverse Proxy & Authentication Guide](https://github.com/9001/copyparty#reverse-proxy)
- [OWASP File Upload & Access Control Security Guidelines](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
