# Postfix main.cf / master.cf SMTP 与 TLS 安全配置审计器

- **批次 / 槽位**: `20261230-g13s` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

面向邮件服务器运维与 CI/CD 的离线静态安全审计 CLI，解析 Postfix main.cf 与 master.cf 服务覆盖项，自动识别开放中继（Open Relay）、明文 TLS 降级、过时协议版本与宽松网络信任范围，支持文本、JSON 与 SARIF 2.1.0 输出。

## 核心机制

基于多行续行展开与精确 token 分词解析 smtpd_relay_restrictions / smtpd_recipient_restrictions、mynetworks / mynetworks_style、smtp(d)_tls_security_level 及 master.cf `-o` 服务级覆盖参数，并按严重度支持 `--fail-on` 门禁退出码。

## V2–V3 实测结果与验收结论

全部 V2 安全规则与红队绕过用例测试 PASS：覆盖开放中继 token 精确匹配、TLS `>=TLSv1.1` / `none` / 弱协议检测、`mynetworks_style=subnet` 检测、`master.cf` `-o` 覆盖解析、SARIF 2.1.0 合法输出及缺失文件退出码 2 处理。

## V2 独立对抗评审整改摘要

- 修复开放中继字符串子串误判，改为严格 token 解析并同时审计 smtpd_relay_restrictions、smtpd_recipient_restrictions 与 mynetworks_style。
- 新增 TLS 协议下限（`>=TLSv1.1` 等）检查与 master.cf `-o` 参数覆盖审计能力。
- 补齐完整 SARIF 2.1.0 报告生成（`--format sarif`）、`--fail-on` 阈值控制与缺失文件规范错误退出码（2）。

## 真实需求证据

- https://github.com/docker-mailserver/docker-mailserver/issues/4416
- https://github.com/docker-mailserver/docker-mailserver/issues/4058
- https://github.com/docker-mailserver/docker-mailserver/issues/3969
- https://github.com/docker-mailserver/docker-mailserver/issues/3926

## 参考项目与文献

- https://www.postfix.org/postconf.5.html
- https://www.postfix.org/SMTPD_ACCESS_README.html
- https://www.postfix.org/FORWARD_SECRECY_README.html
