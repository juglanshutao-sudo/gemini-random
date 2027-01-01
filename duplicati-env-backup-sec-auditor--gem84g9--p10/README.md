# Duplicati `.env` 与 CLI 备份加密及 Web UI 安全审计器

- **项目编号**：`duplicati-env-backup-sec-auditor--gem84g9--p10`
- **所属批次**：`20270101-gem-84g9`（槽位 `P10`，类别 `C`）
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`duplicati_sec_auditor.py`

## 简介

离线审计 Duplicati 备份服务的 `.env` 与 CLI 启动参数，覆盖禁用远程加密（`--no-encryption`）、弱备份口令（`--passphrase`）、Web UI 全网卡绑定（含 `0.0.0.0:8200` 端口后缀）、缺失/弱 Web 密码、本地 SQLite 设置库加密关闭或缺失密钥、逗号列表通配 Hostname（DNS 重绑定）及 TLS 证书校验绕过（`--accept-any-ssl-certificate`）。

## 运行与验证

运行 `python3 duplicati_sec_auditor.py --self-test` 或 `python3 duplicati_sec_auditor.py path/to/config [--json]`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-B 检出引号注释、转义引号 CLI 标志、`0.0.0.0:8200` 端口后缀、逗号通配 Hostname、显式开启加密却缺 `SETTINGS_ENCRYPTION_KEY` 及缺少修复输出/退出码 → V3 全部修复并通过全量自测（insecure=7 findings, hardened=0）。

## 参考资料

- [Duplicati Official Documentation — Server & Environment Variables](https://docs.duplicati.com/en/latest/07-other-command-line-utilities/)
- [Duplicati Security — Settings Database Encryption & Web UI Hardening](https://docs.duplicati.com/en/latest/01-introduction/)
- [OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)
