# CoreDNS Corefile DNS 安全与区域传输审计器

- **批次 / 槽位**: `20261230-g14t` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

面向 Kubernetes 与自建 DNS 集群的 CoreDNS Corefile 静态安全审计 CLI，检测无限制区域传输 `transfer { to * }`、未加密公网上游转发、DoT `tls://` 缺失 `tls_servername` SNI、缺少防环 `loop` 插件、公网暴露 `health`/`prometheus` 及缺失 `acl` 访问控制。

## 核心机制

采用花括号词法切分解析器（同时兼容单行压缩块与多行嵌套插件子块），精确追踪每个插件子块内部的 `to *`、`tls_servername` 与 `acl { block }` 规则，消除仅按行扫描导致的跨块误报与单行块漏报。

## V2–V3 实测结果与验收结论

全部 V2 单元测试与红队用例 PASS：精准捕获单行 `. { forward . tls://1.1.1.1; transfer { to * } }`、`forward` 缺失 `tls_servername`、仅含 `allow` 而无 `block` 的失效 `acl` 与裸 `health` 监听，SARIF 2.1.0 验证通过。

## V2 独立对抗评审整改摘要

- 重构 Corefile 解析器为花括号词法树模型，支持单行块与多行嵌套插件子块独立归属，消除跨插件误判。
- 补齐 `forward` DoT SNI 缺失检测、`transfer` 子块 `to *` 检测、`acl` 缺失 `block` 检测及裸 `health` 端口暴露审计。
- 支持文本、JSON 与 SARIF 2.1.0 输出及 `--fail-on` CI 门禁退出码。

## 真实需求证据

- https://github.com/coredns/coredns/issues/6059
- https://github.com/coredns/coredns/issues/6076
- https://github.com/coredns/coredns/issues/6166
- https://github.com/coredns/coredns/issues/7196
- https://github.com/coredns/coredns/issues/7198

## 参考项目与文献

- https://coredns.io/plugins/forward/
- https://coredns.io/plugins/transfer/
- https://coredns.io/plugins/tls/
