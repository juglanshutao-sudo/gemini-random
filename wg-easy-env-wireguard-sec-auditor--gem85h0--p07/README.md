# wg-easy `.env` WireGuard VPN 管理端安全审计器

- **项目编号**：`P07` / `wg-easy-env-wireguard-sec-auditor--gem85h0--p07`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`C`（真实需求安全/工程工具）
- **入口文件**：`wgeasy_env_auditor.py`
- **独立评审数**：1

## 简介

面向 wg-easy v14+ WireGuard VPN Web 管理端的 `.env` 离线安全审计工具，覆盖 8 条规则（WG001–WG008）：禁用明文 PASSWORD、bcrypt PASSWORD_HASH 成本 >=12 与 docker-compose `$$` 反转义、全接口绑定（0.0.0.0/[::]）、INSECURE cookie、DNS 泄漏防护及 PostUp/PostDown 命令注入检测。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-B 意见：支持 docker-compose `$$` 反转义并强制 bcrypt cost>=12、统一剥离 HOST 端口与 IPv6 方括号、WG008 改用大小写不敏感词边界正则、移除未使用的死代码；复测 vuln_findings=8, hardened_score=100。

## 权威参照

- [wg-easy GitHub Repository — Environment Variables & Security](https://github.com/wg-easy/wg-easy)
- [WireGuard Official Quick Start & Configuration](https://www.wireguard.com/quickstart/)
- [OWASP Password Storage Cheat Sheet (bcrypt)](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
