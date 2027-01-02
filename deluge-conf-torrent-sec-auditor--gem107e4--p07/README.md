# Deluge core.conf / web.conf 客户端配置安全审计器

- **项目 ID**：`deluge-conf-torrent-sec-auditor--gem107e4--p07`
- **批次 / 槽位**：`20270102-gem-107e4` / `P07`
- **类别**：`C`（实用工程安全审计与工具）
- **入口文件**：`deluge_audit.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

原生解析 Deluge 双拼接 JSON 配置文件的离线安全审计 CLI（9 条规则 DELUGE-001~009 + JSON 语法守护），检测远程 RPC 暴露、UPnP/NAT-PMP、加密降级、RC4、明文 WebUI、IPv4/IPv6 通配绑定与默认密码哈希。

## 真实需求证据

自托管 NAS/Seedbox 环境中 Deluge 采用双拼接 JSON 格式（`{meta}{config}`），常见安全隐患包括保留默认 WebUI 密码哈希 `deluge`、`allow_remote: true` 暴露 RPC、禁用协议加密及通配符绑定明文 HTTP。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-B 修复：增加 `not isinstance(st, bool)` 消除 `session_timeout: false` 误报、规范化 `[::]` IPv6 通配符绑定、大小写无关比对 `pwd_sha1` 及捕获 `json.JSONDecodeError`；自测全过。

## 权威参照（References）

- [Deluge Official Documentation: ThinClient & Security](https://dev.deluge-torrent.org/wiki/UserGuide/ThinClient)
- [Deluge GitHub Repository (deluge-torrent/deluge)](https://github.com/deluge-torrent/deluge)
- [OWASP Top 10: Security Misconfiguration](https://owasp.org/Top10/A05_2021-Security_Misconfiguration/)
