# Dovecot IMAP/POP3 配置安全静态审计器 (dovecot.conf TLS & Auth Auditor)

- **批次 / 槽位**: `20261230-g15u` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

面向邮件服务器运维与 CI/CD 的 Dovecot dovecot.conf 静态安全审计 CLI，自动检测 TLS 降级、明文认证、弱协议/弱加密套件、密码日志泄露与未加密监听端口，原生支持 JSON 与 SARIF 2.1.0 输出及 --fail-on 门禁退出码。

## 核心机制

基于块栈与单行花括号解析器提取 Dovecot 配置键值，按词元独立解析 ssl_protocols 与 OpenSSL ssl_cipher_list（免疫 !SSLv2 TLSv1 与 !aNULL+RC4 绕过），并结合顶层 ssl 模式联动判定 143/110 端口风险。

## V2–V3 实测结果与验收结论

通过全部红队对抗单测与 CLI SARIF 2.1.0 端到端测试：精准拦截 ssl=off、!SSLv2 TLSv1 混合弱协议、!aNULL+RC4/ADH 弱套件、单行块 protocol imap { ssl = no } 与 auth_verbose_passwords=yes，且加固配置（含 ssl=required + STARTTLS 143 端口）零误报。

## V2 独立对抗评审整改摘要

- 修复 CRITICAL 绕过：将 ssl_protocols 改为逐词元检查，彻底封堵 '!SSLv2 TLSv1' 抑制弱协议告警的漏洞。
- 补齐单行块解析、OpenSSL 多分隔符（:+空格）弱套件检测、ssl=off/disabled 白名单拦截与 auth_verbose_passwords 规则。
- 联动顶层 ssl=required 消除 STARTTLS 143/110 端口误报，并补充静态 RULE_CATALOG、security-severity 与 CLI SARIF 单测。

## 真实需求证据

- https://github.com/advisories/GHSA-7923-h3mf-4442
- https://github.com/advisories/GHSA-fx6f-5qgf-9fmx
- https://github.com/advisories/GHSA-3322-wpc2-p4m7
- https://github.com/dovecot/docker/issues/19
- https://github.com/advisories/GHSA-fx63-vgj4-88r8

## 参考项目与文献

- https://doc.dovecot.org/main/core/config/ssl.html
- https://doc.dovecot.org/main/core/config/auth/overview.html
- https://doc.dovecot.org/2.3/settings/core/
