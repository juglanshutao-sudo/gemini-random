# Vector vector.toml 可观测性管线 API、TLS、模板路径遍历与密钥审计器

- **批次 / 槽位**: `20261230-g17w` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

基于 Python 3.11+ 标准库 tomllib 离线解析 Vector TOML 配置，检测暴露的 GraphQL/API 监听端口、关闭 TLS 证书或主机名校验、明文 HTTP 上报端点、file sink 模板路径遍历（CVE-2026-77621）与硬编码凭据，支持 Text/JSON/SARIF 2.1.0。

## 核心机制

采用 urllib.parse.urlparse 精确解析主机名防御 http://127.0.0.1.evil.com 子串伪装，使用 ipaddress 检测 0.0.0.0 / [::0] / :: 通配地址，并扫描 file sink 路径中的 {{ ... }} 模板注入风险。

## V2–V3 实测结果与验收结论

全部红队绕过与加固配置单测通过（2/2 OK），精准拦截 [::0]:8686、http://127.0.0.1.evil.com、file sink 模板路径遍历及硬编码 token。

## V2 独立对抗评审整改摘要

- 用 urllib.parse.urlparse 替换子串匹配，封堵 http://127.0.0.1.evil.com 伪回环绕过。
- 基于 ipaddress 识别 [::0]:8686 / [::]:8686 等非回环 API 监听绑定。
- 新增 VECTOR-PATH-001 规则检测 file sink path 中的 {{ ... }} 模板注入（CVE-2026-77621）。

## 公开可核验真实需求证据

- https://github.com/vectordotdev/vector/security/advisories/GHSA-rrfg-9487-mhp6
- https://nvd.nist.gov/vuln/detail/CVE-2026-77621
- https://osv.dev/vulnerability/CVE-2026-77620
- https://github.com/vectordotdev/vector/issues/20152

## 参考项目与文献

- https://vector.dev/docs/reference/configuration/api/
- https://vector.dev/docs/reference/configuration/tls/
- https://vector.dev/docs/reference/configuration/secrets/
