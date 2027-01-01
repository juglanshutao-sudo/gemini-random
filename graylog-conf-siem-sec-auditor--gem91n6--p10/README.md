# Graylog `server.conf` SIEM 日志平台离线安全配置审计器

- **项目编号**：`graylog-conf-siem-sec-auditor--gem91n6--p10`（批次 `20270101-gem-91n6` · 槽位 `P10`）
- **分类**：`C` — 零依赖安全审计与运维工具（真实需求证据）
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

针对开源 SIEM 平台 Graylog 的离线安全配置审计 CLI，检测 8 项关键安全风险（password_secret <64 字符、无效 root_password_sha2、非回环明文 HTTP、TLS 证书缺失、宽松 CORS、通配符搜索 DoS、0.0.0.0/0 信任代理、明文后端 OpenSearch 节点）。

## 快速运行

- 入口文件：`auditor.py`
- 运行方式：`python3 auditor.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审（NEEDS_FIX）修复 http_bind_address 对裸 IPv6 回环地址 ::1 的误报解析缺陷（兼容 [host]:port、host:port 与裸 IPv6），并在 parse_graylog_conf 中增加行内 # 注释与引号剥离。

## 权威参照（References）

- [Graylog Official Documentation — server.conf Configuration Reference](https://go2docs.graylog.org/current/setting_up_graylog/server.conf.html)
- [Graylog Official Documentation — Configuring HTTPS / TLS](https://go2docs.graylog.org/current/setting_up_graylog/https.html)
- [CIS / OWASP Logging & SIEM Hardening Guidelines](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
