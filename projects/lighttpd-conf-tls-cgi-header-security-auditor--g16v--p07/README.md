# Lighttpd lighttpd.conf TLS、目录浏览、CGI/WebDAV 与安全响应头审计器

- **批次 / 槽位**: `20261230-g16v` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

离线扫描 Lighttpd 配置文件中的目录浏览开启、弱 TLS 协议（MinProtocol/Protocol）、多行弱 OpenSSL 密码套件与 @SECLEVEL=0、server.tag 版本泄露、mod_cgi/mod_webdav 高危处理器以及缺失/无效（如 max-age=0）的 HSTS 与 X-Content-Type-Options 响应头，支持 SARIF 2.1.0。

## 核心机制

采用全文注释剥离后的多行语句匹配，支持 =、:=、+= 赋值语法，精准区分 TLSv1.3 与 TLSv1.0/1.1 协议，并对 setenv.add-response-header 块内 HSTS max-age>0 与 nosniff 值做语义校验。

## V2–V3 实测结果与验收结论

全部红队绕过与加固单测通过（2/2 OK），成功检出多行 CipherString、Protocol +TLSv1.0、max-age=0、:= 赋值与 webdav.activate，且对 TLSv1.3 零误报。

## V2 独立对抗评审整改摘要

- 从逐行扫描升级为全文注释剥离+多行匹配，修复跨行 CipherString 与 := 操作符漏报。
- 增强 LIGHTTPD-TLS-001 覆盖 Protocol => '-ALL, +TLSv1.0'，并用词边界+负向前瞻消除 TLSv1.3 误报，补充 @SECLEVEL=0/MEDIUM/SHA1 密码检查。
- 收紧 LIGHTTPD-HDR-001 校验 setenv.add-response-header 中 HSTS max-age>0 与 nosniff 值，新增 webdav.activate 检测。

## 真实需求证据

- https://github.com/advisories/GHSA-q6m4-mc63-6534
- https://github.com/advisories/GHSA-fvx8-q97q-cw73
- https://github.com/advisories/GHSA-23jw-jg3f-6352
- https://github.com/advisories/GHSA-qfjw-8qqh-5c6x

## 参考项目与文献

- https://redmine.lighttpd.net/projects/lighttpd/wiki/Docs_ConfigurationOptions
- https://redmine.lighttpd.net/projects/lighttpd/wiki/mod_cgi
- https://redmine.lighttpd.net/projects/lighttpd/wiki/Mod_fastcgi
- https://redmine.lighttpd.net/projects/lighttpd/wiki/Release-1_4_68
