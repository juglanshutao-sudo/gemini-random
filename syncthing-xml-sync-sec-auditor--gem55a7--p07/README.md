# Syncthing 节点 config.xml 安全配置审计器

- **项目 ID**：`syncthing-xml-sync-sec-auditor--gem55a7--p07`
- **批次号**：`20261231-gem-55a7`（槽位 `P07`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_syncthing.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

基于标准库 xml.etree.ElementTree 的 Syncthing config.xml 离线审计器，检测非回环 GUI 无认证/无 TLS、非 bcrypt 明文口令、insecureAdminAccess、insecureSkipHostcheck、弱 API Key 及设备 autoAcceptFolders，自测全部通过。

## 真实需求证据

Syncthing 官方安全文档与 CVE/社区运维案例反复强调将 Web GUI 暴露到非回环网卡且无密码/无 TLS、开启 insecureAdminAccess 或 insecureSkipHostcheck（DNS 重绑定）及 autoAcceptFolders 带来的高危风险。

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：将所有非回环地址（host not in {localhost, 127.0.0.1, ::1}）统一判为暴露面、将 bcrypt 校验收紧至 ($2a$, $2b$, $2y$) 并移除无操作死代码段，自测通过 (6/6/0)。

## 权威参照（≥ 3 项）

- [Syncthing Documentation — Security Principles & GUI Hardening](https://docs.syncthing.net/users/security.html)
- [Syncthing Documentation — Syncthing Configuration (config.xml)](https://docs.syncthing.net/users/config.html)
- [OWASP Authentication Cheat Sheet — Password Storage (bcrypt)](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
