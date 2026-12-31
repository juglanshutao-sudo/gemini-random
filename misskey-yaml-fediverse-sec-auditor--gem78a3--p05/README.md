# Misskey Fediverse 节点 default.yml 配置安全审计器

- **项目编号**：`misskey-yaml-fediverse-sec-auditor--gem78a3--p05`
- **所属批次**：`20270101-gem-78a3`（P05）
- **类别**：C · 自托管与DevSecOps配置安全审计
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

离线审计 Misskey `.config/default.yml` 的 Python 安全配置审计器（MK-01~MK-08），覆盖 HTTPS url、PostgreSQL/Redis 强口令、基于 ipaddress 重叠检测的 SSRF 内网段拦截、Authorized Fetch、远程媒体代理、文件大小 DoS 与多协议代理明文凭据检测。

## 真实需求证据

Misskey 自托管 Fediverse 实例在生产运维中频繁因 default.yml 使用示例 PostgreSQL 密码、Redis 无鉴权、allowedPrivateNetworks 放行内网/云元数据段导致 ActivityPub 媒体代理 SSRF，或在 proxy 字段硬编码明文凭据而暴露安全风险。

## V3 评审修复与复验记录

响应独立评审意见：(1) 对齐 docstring 规则编号 MK-05..MK-08；(2) 用 `ipaddress.ip_network.overlaps()` 全面检测私有/回环/链路本地/元数据 CIDR；(3) 改用 `urllib.parse.urlparse` 审计 http/https/socks5 代理凭据且忽略注释；(4) 增加 `yaml.YAMLError` 异常捕获与引号感知 fallback 解析。复验 PASS（insecure=8, score=0; hardened=0, score=100）。

## 权威参照

- [Misskey Official Configuration Documentation](https://misskey-hub.net/en/docs/for-admin/install/manual/)
- [Misskey GitHub Repository (.config/example.yml)](https://github.com/misskey-dev/misskey)
- [OWASP Server-Side Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
