# ProFTPD FTP TLS 与 Chroot 安全静态审计器 (proftpd.conf Security Auditor)

- **批次 / 槽位**: `20261230-g15u` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

面向 FTP/FTPS 文件服务的 ProFTPD proftpd.conf 静态安全审计 CLI，自动审计 DefaultRoot chroot 逃逸、RootLogin、匿名写入 <Limit>、FTPS 强制加密与协议/套件强度，支持 SARIF 2.1.0 与 --fail-on。

## 核心机制

基于块栈追踪 global/<VirtualHost>/<Anonymous>/<Limit> 多层作用域，对 DefaultRoot 执行 posixpath.normpath 规范化防 /var/.. 绕过，并对 TLSProtocol 逐词元排除 -SSLv2/-TLSv1 否定项。

## V2–V3 实测结果与验收结论

通过红队测试与 SARIF 2.1.0 验证：精准检出 DefaultRoot /var/..、TLSRequired auth 半加密、<VirtualHost> 内 TLSEngine off、!aNULL+RC4 弱套件与匿名 <Limit ALL> AllowAll；加固配置 TLSProtocol ALL -SSLv2 -SSLv3 -TLSv1 -TLSv1.1 彻底消除误报。

## V2 独立对抗评审整改摘要

- 修复 HIGH 误报：TLSProtocol 改为逐词元检查并忽略 -/! 否定项，避免合规加固配置在 CI 中误败。
- 修复 CRITICAL 作用域绕过：按 global 与各 <VirtualHost> 独立追踪 TLSEngine/DefaultRoot，拦截 VirtualHost 内关闭 TLS 及 TLSRequired auth/ctrl/data 半加密。
- 使用 posixpath.normpath 封堵 DefaultRoot /var/.. 绕过，将 <Limit> 升级为嵌套深度计数并覆盖 ALL/RNFR/RNTO/SITE_CHMOD，补齐静态 RULE_CATALOG 与 CLI/SARIF 测试。

## 真实需求证据

- https://github.com/proftpd/proftpd/issues/2170
- https://github.com/advisories/ghsa-wxc2-grp8-f55h
- https://github.com/proftpd/proftpd/issues/1931
- https://github.com/advisories/GHSA-cf42-x7h8-3v3q
- https://github.com/advisories/GHSA-mw3w-3jx9-mhff

## 参考项目与文献

- http://www.proftpd.org/docs/contrib/mod_tls.html
- http://www.proftpd.org/docs/directives/configuration_full.html
- http://www.proftpd.org/docs/howto/TLS.html
- http://www.proftpd.org/docs/howto/Limit.html
