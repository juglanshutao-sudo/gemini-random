# Kong Gateway kong.conf Admin API、CIDR 信任、PostgreSQL TLS 与无服务器插件审计器

- **槽位 / 批次**: `P08` / `20261230-g20z`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计 Kong Gateway kong.conf 配置文件，检测 admin_listen / admin_gui_listen / status_listen 通配暴露、HTTP/2 DoS 暴露面、trusted_ips 超宽 CIDR（含 /1 拆分绕过）、PostgreSQL TLS/证书校验关闭与弱明文口令、过旧 SSL/TLS 协议、lua_ssl_verify_depth≤0 与高危自定义 Lua 插件，输出 Text/JSON/SARIF 2.1.0。

## 核心机制

采用 ipaddress.ip_network 解析 trusted_ips 前缀长度（拦截 prefixlen ≤ 1 的 0.0.0.0/1+128.0.0.0/1 拆分绕过）与全词元协议切分，消除 TLSv1.2 被 TLSv1 子串误匹配的问题。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，精准检出 [::ffff:0.0.0.0]:8001、*:8002、0.0.0.0/1 拆分网段、lua_ssl_verify_depth=-1、弱 pg_password 与 pre-function 插件，同时确保 TLSv1.2 TLSv1.3 加固配置零误报。

## V2 独立对抗评审整改摘要

- 支持带引号值解析与 ipaddress 全格式通配监听检测（覆盖 admin_listen / admin_gui_listen / status_listen），并用 ip_network 拦截 prefixlen<=1 的 CIDR 绕过。
- 将 ssl_protocols 改为空白/逗号全词元匹配修复 TLSv1.2 误报，补齐 lua_ssl_verify_depth<=0、pg_password（豁免 {vault://）与 pre-function/post-function/serverless-functions 规则。

## 公开可核验需求证据

- https://developer.konghq.com/support/security/security-advisory-cve-2026-49975/
- https://github.com/advisories/GHSA-pp62-fqr3-cc65
- https://developer.konghq.com/support/security/security-advisory-cve-2023-44487/
- https://developer.konghq.com/support/security/

## 参考项目与文献

- https://developer.konghq.com/gateway/configuration/
- https://developer.konghq.com/gateway/manage-kong-conf/
- https://developer.konghq.com/gateway/secure-the-admin-api/
- https://developer.konghq.com/admin-api/
