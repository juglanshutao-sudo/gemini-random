# Gitea app.ini 注册开放、Webhook SSRF、TLS 与授权配置安全审计器

- **槽位 / 批次**: `P09` / `20261230-g18x`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线扫描 Gitea app.ini 配置文件，检测未关闭开放注册（DISABLE_REGISTRATION）、Webhook ALLOWED_HOST_LIST 过宽或允许私网 SSRF、明文 HTTP PROTOCOL、弱/缺失 SECRET_KEY 与 INTERNAL_TOKEN、启用危险安装锁缺失等风险，输出 SARIF 2.1.0。

## 核心机制

按 INI 节语义解析 [service]、[webhook]、[server]、[security] 与 [database]，精确检查 ALLOWED_HOST_LIST 枚举（* / private / loopback）及密钥强度。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，精准检出开放注册、webhook private/wildcard SSRF、明文 HTTP 及默认/短 SECRET_KEY，加固配置零误报。

## V2 独立对抗评审整改摘要

- 强化 webhook ALLOWED_HOST_LIST 逗号列表解析，精准识别 private/loopback/* 放行组合。
- 补齐 INSTALL_LOCK、SECRET_KEY 长度及 TLS 协议检测，支持 SARIF 2.1.0。

## 公开可核验需求证据

- https://github.com/go-gitea/gitea/security/advisories/GHSA-m6qc-j894-7h9r
- https://github.com/go-gitea/gitea/security/advisories/GHSA-q423-49rw-g9mh
- https://github.com/go-gitea/gitea/issues/39760
- https://github.com/go-gitea/gitea/issues/35828
- https://github.com/go-gitea/gitea/issues/32420

## 参考项目与文献

- https://docs.gitea.com/administration/config-cheat-sheet
- https://docs.gitea.com/administration/https-setup
- https://docs.gitea.com/usage/webhooks
