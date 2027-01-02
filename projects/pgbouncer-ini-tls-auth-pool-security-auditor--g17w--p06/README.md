# PgBouncer pgbouncer.ini TLS、认证方式、连接池与密钥安全审计器

- **批次 / 槽位**: `20261230-g17w` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

离线扫描 PgBouncer INI 配置文件，检测弱 auth_type（trust/any/plain/md5）、TCP 监听未启用或未校验证书的客户端/服务端 TLS、弱 TLS 协议版本、IPv4/IPv6 通配监听（* / 0.0.0.0 / :: / [::]）、过权 admin_users、[databases] 明文密码及过宽 unix_socket_mode，支持 SARIF 2.1.0。

## 核心机制

结合 ipaddress 解析 IPv4/IPv6 任意通配监听地址，区分纯 Unix Socket 部署与 TCP 监听消除误报，并对逗号分隔带引号管理员列表与 [databases] 连接串明文 password 做语义审计。

## V2–V3 实测结果与验收结论

全部红队绕过与纯 Unix Socket 加固回归测试通过（2/2 OK），8 条规则精准检出 [::]、"root"、password=plaintext_secret 与 0777 权限，并对纯本地 Socket 加固配置零误报。

## V2 独立对抗评审整改摘要

- 通过 ipaddress 识别 [::] / :: / 0.0.0.0 / * 全部通配监听地址，修复 IPv6 方括号漏报。
- 新增 [databases] 节硬编码明文 password= 检测（PGBOUNCER-DB-001）与带引号 admin_users/stats_users 剥离校验。
- 当未配置 listen_addr（纯 Unix Socket 模式）时跳过 TCP 客户端 TLS 规则，消除合法本地部署误报。

## 公开可核验真实需求证据

- https://github.com/advisories/GHSA-vjv5-3g46-r9cv
- https://github.com/advisories/GHSA-r44x-6j2h-47jr
- https://github.com/advisories/GHSA-6mw5-fh9r-7pgv
- https://access.redhat.com/security/cve/cve-2026-6668
- https://github.com/pgbouncer/pgbouncer/issues/1186

## 参考项目与文献

- https://www.pgbouncer.org/config.html
- https://github.com/pgbouncer/pgbouncer/blob/master/SECURITY.md
- https://github.com/pgbouncer/pgbouncer/blob/master/doc/security-self-assessment.md
