# frp (frps/frpc .toml) 内网穿透隧道安全配置审计器

- **项目 ID**：`frp-toml-tunnel-sec-auditor--gem104b1--p07`
- **批次 / 槽位**：`20270102-gem-104b1` / `P07`
- **分类**：C · 安全配置审计与协议调试
- **入口文件**：`audit_frp.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

基于 Python 标准库 tomllib 解析 frps/frpc TOML 配置，审计 FRP-001 至 FRP-009 九项高危基线；V3 优化 FRP-005 规则，仅在管理面板监听非回环地址且缺少有效 certFile/keyFile 时告警，消除仅绑定 127.0.0.1 时的误报。

## 真实需求证据

开源内网穿透工具 frp v0.52+ 迁移至 TOML 配置后，常见弱 auth.token、关闭 transport.tls.force、公网暴露 webServer 管理面板、缺少 allowPorts 限制及裸 TCP 暴露 SSH/DB/Redis 端口导致内网横向入侵。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 B（MINOR_FIX）：指出 FRP-005 对仅绑定 127.0.0.1 的管理面板也触发未配 TLS 告警，且未核验 tls 表内 certFile/keyFile 字段完整性。
- **V3 修复与复验**：更新 FRP-005 仅当 addr 不在 (127.0.0.1, ::1, localhost) 且缺少有效 certFile/keyFile 时告警，自测 9 项高危配置检出、安全基线 100/100。

## 权威参照（≥3）

- [fatedier/frp Official Documentation — Server & Client Configuration](https://gofrp.org/en/docs/reference/server-configures/)
- [fatedier/frp — Security & TLS Encryption Best Practices](https://gofrp.org/en/docs/features/common/network/network-tls/)
- [CWE-284: Improper Access Control & Exposure of Admin Interfaces](https://cwe.mitre.org/data/definitions/284.html)
