# Fluent Bit fluent-bit.conf HTTP API、TLS、认证与路径遍历安全审计器

- **批次 / 槽位**: `20261230-g17w` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

离线审计 Fluent Bit 经典 INI 风格管线配置，覆盖 CVE-2024-4323 HTTP 监控端点暴露、CVE-2025-12969 in_forward 缺失 Shared_Key、CVE-2025-12972 out_file 路径遍历、TLS 未启用或关闭证书校验、缺失背压 Mem_Buf_Limit 以及硬编码凭据（含 ${VAR:-default} 默认值泄露），输出 SARIF 2.1.0。

## 核心机制

按 [SERVICE]/[INPUT]/[OUTPUT] 节解析键值并对双引号/单引号包裹值统一规范化，结合 ipaddress 检测 IPv6 通配绑定，并识别环境变量回退语法 ${VAR:-secret} 中的硬编码密钥。

## V2–V3 实测结果与验收结论

全部红队绕过与加固配置单测通过（2/2 OK），准确捕获引号包裹值 "On"/"[::]"/"Off"、${VAR:-fallback_secret}、无 Shared_Key 的 forward 输入与未配置安全 File 的 file 输出。

## V2 独立对抗评审整改摘要

- 统一剥离配置值外层引号，封堵 HTTP_Server "On"、HTTP_Listen "[::]"、tls.verify "Off" 绕过。
- 补齐 CVE-2025-12969（in_forward 缺失 Shared_Key）与 CVE-2025-12972（out_file 路径遍历/缺失固定 File）专项规则。
- 增强凭据规则识别 ${ENV:-hardcoded_default} 默认值硬编码泄露。

## 公开可核验真实需求证据

- https://nvd.nist.gov/vuln/detail/cve-2024-4323
- https://github.com/advisories/GHSA-68mr-468g-4wmg
- https://github.com/advisories/GHSA-2949-r76x-4vc4
- https://github.com/advisories/GHSA-mjmc-4hm9-g39m

## 参考项目与文献

- https://docs.fluentbit.io/manual/administration/monitoring
- https://docs.fluentbit.io/manual/administration/transport-security
- https://docs.fluentbit.io/manual/administration/backpressure
