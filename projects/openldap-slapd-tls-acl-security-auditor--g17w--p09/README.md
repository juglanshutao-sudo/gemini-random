# OpenLDAP slapd.conf TLS、ACL 访问控制、匿名绑定与口令哈希审计器

- **批次 / 槽位**: `20261230-g17w` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

离线审计 OpenLDAP slapd.conf 配置文件，检测明文或非强白名单 rootpw 哈希、弱 TLSProtocolMin（<3.3/TLSv1.2）、缺失传输加密要求（security tls=1 / ssf>=128）、宽泛匿名/通配 ACL（含 manage/write/read）及未精确禁用匿名绑定（CVE-2026-44551），支持 SARIF 2.1.0。

## 核心机制

遵循 slapd.conf(5) 缩进续行规范先展开逻辑指令行，以强哈希白名单（ARGON2/SSHA256/SSHA512/PBKDF2/SSHA）取代弱黑名单，精确区分 disallow bind_anon 与 bind_anon_dn。

## V2–V3 实测结果与验收结论

全部红队绕过与加固单测通过（2/2 OK），精准捕获多行缩进 access to * / by anonymous manage、{SMD5} 弱哈希、disallow bind_anon_dn 伪禁用与带引号 TLSProtocolMin "3.1"。

## V2 独立对抗评审整改摘要

- 实现 slapd.conf(5) 多行缩进续行展开（支持公共缩进剥离），封堵跨行 access to * / by anonymous manage 绕过。
- 将 rootpw 改为强哈希白名单检查（捕获 {SMD5}/{MD5}/{SHA}/{CRYPT}），精确匹配 disallow bind_anon 防止 bind_anon_dn 绕过。
- 支持带引号 TLSProtocolMin 解析并把 manage 纳入高危 ACL 权限检测。

## 公开可核验真实需求证据

- https://github.com/advisories/GHSA-26fx-c7cw-5jh4
- https://github.com/advisories/GHSA-gcc9-wqf3-69qj
- https://github.com/advisories/GHSA-2r4p-jpmg-48f4

## 参考项目与文献

- https://www.openldap.org/doc/admin26/security.html
- https://www.openldap.org/doc/admin26/tls.html
- https://www.openldap.org/doc/admin26/access-control.html
