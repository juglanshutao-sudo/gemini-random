# FRP frps.toml 认证 Token、Dashboard 暴露、强制 TLS 与端口限制审计器

- **槽位 / 批次**: `P08` / `20261230-g18x`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

基于 Python 标准库 tomllib 离线解析 FRP 服务端 frps.toml 配置，检测缺失或弱 auth.token、transport.tls.force 未开启、webServer Dashboard 无认证/通配绑定、未限制 allowPorts 以及 sshTunnelGateway DoS 暴露（CVE-2026-73564），支持 Text/JSON/SARIF 2.1.0。

## 核心机制

解析 TOML 嵌套表（auth、transport.tls、webServer、sshTunnelGateway），结合 ipaddress 校验 IPv4/IPv6 通配地址与端口范围安全策略。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，精准检出弱 auth.token、tls.force=false、暴露的 webServer Dashboard、缺失 allowPorts 与 sshTunnelGateway 开启风险。

## V2 独立对抗评审整改摘要

- 兼容 FRP 新版 TOML 嵌套字段与默认值推断（默认 tls.force=false 显式预警）。
- 加入 webServer 绑定地址 IPv6 通配检测与强认证加固校验。

## 公开可核验需求证据

- https://github.com/fatedier/frp/security/advisories/GHSA-26gq-p25f-99cp
- https://github.com/fatedier/frp/issues/4989
- https://github.com/fatedier/frp/issues/4538
- https://github.com/fatedier/frp/issues/3704

## 参考项目与文献

- https://gofrp.org/en/docs/reference/server-configures/
- https://gofrp.org/en/docs/features/common/network/network-tls/
- https://gofrp.org/en/docs/features/common/authentication/
- https://github.com/fatedier/frp/blob/dev/conf/frps_full_example.toml
