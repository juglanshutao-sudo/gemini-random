# Varnish VCL 缓存投毒、PURGE/BAN ACL 与认证缓存安全审计器

- **批次 / 槽位**: `20261230-g16v` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

针对 Varnish VCL 边缘缓存配置的离线静态审计工具，检测无 ACL 保护或含 /0 通配的 PURGE/BAN 接口、未清洗的缓存投毒头（X-Forwarded-Host/X-Original-URL/X-Forwarded-Proto 等）、X-Forwarded-For 伪造追加、剥离 Authorization/Cookie 导致的认证响应缓存泄露与指纹头暴露，支持 SARIF 2.1.0。

## 核心机制

基于引号感知状态机词法器剥离 /* */、//、# 注释并保留 "..." 与 {"..."} 长字符串，采用花括号配对块提取分析 vcl_deliver 与 acl 块，并按每个缓存投毒头独立校验 unset/set/hash_data 清洗状态。

## V2–V3 实测结果与验收结论

全部红队绕过与误报回归测试通过（2/2 OK），准确捕获正则 PURGE/BAN、/0 ACL、跨头抑制与 Cookie 剥离，且对嵌套 if 块的 vcl_deliver 零误报。

## V2 独立对抗评审整改摘要

- 重写引号与长字符串感知 VCL 注释剥离器及花括号配对块提取器，修复 vcl_deliver 嵌套大括号截断误报。
- 扩展 VARNISH-ACL-001 覆盖 req.method ~ 正则、ban() 调用、前置 client.ip ACL 及 acl 块内 0.0.0.0/0 通配检测。
- 将 VARNISH-POISON-001 改为逐头独立校验并扩展至 8 个常见投毒头，补充 unset req.http.Cookie 检测。

## 真实需求证据

- https://github.com/advisories/ghsa-m9gq-cmcj-p62x
- https://github.com/advisories/GHSA-26pg-g54q-jv62
- https://github.com/advisories/GHSA-ccgv-pvfh-c426
- https://github.com/advisories/GHSA-c3wj-m54r-wfgq
- https://github.com/varnishcache/varnish-cache/issues/3963

## 参考项目与文献

- https://varnish-cache.org/docs/trunk/users-guide/purging.html
- https://varnish-cache.org/docs/7.0/users-guide/vcl-built-in-subs.html
- https://varnish-cache.org/docs/8.0/users-guide/
- https://vinyl-cache.org/docs/trunk/users-guide/vcl-example-acls.html
