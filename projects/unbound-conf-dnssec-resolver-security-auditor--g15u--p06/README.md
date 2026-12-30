# Unbound DNSSEC 解析器配置安全静态审计器 (unbound.conf Security Auditor)

- **批次 / 槽位**: `20261230-g15u` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

面向递归 DNS 解析器运维的 Unbound unbound.conf 静态安全审计 CLI，自动检测开放递归解析、DNSSEC 宽松模式、DoT 上游证书与 SNI 缺失、remote-control 通配符暴露与隐私开关，支持 SARIF 2.1.0 与 --fail-on。

## 核心机制

采用指令感知注释剥离（仅在 forward-addr 保留 #hostname SNI）、ipaddress 网络解析识别全局与半段拼接 CIDR（0.0.0.0/1 + 128.0.0.0/1），并逐条核验 forward-addr SNI 与 @port 后缀控制接口。

## V2–V3 实测结果与验收结论

通过全部红队单测与 SARIF 2.1.0 验证：成功捕获 allow#comment 注释绕过、0.0.0.0/1+128.0.0.0/1 拆段开放递归、0.0.0.0@8953 控制面暴露、tls-system-cert: no 假开启与多条 forward-addr 漏配 SNI，加固配置零误报。

## V2 独立对抗评审整改摘要

- 修复 3 项 CRITICAL 绕过：仅对 forward-addr 保留非空白后 # 号（封堵 access-control allow#comment 绕过）；引入 ipaddress 检测拆分 CIDR 与扩展 IPv6；对 control-interface 拆分 @port 后缀拦截 0.0.0.0@8953。
- 修复 tls-system-cert: no 误判为已启用的缺陷，改为真值检查并逐行核验每个 forward-addr 的非空 #hostname SNI，同时启用通配符 interface 告警。
- 补齐静态 RULE_CATALOG 与 CLI/SARIF 端到端测试。

## 真实需求证据

- https://github.com/advisories/ghsa-r7j4-9v27-x32x
- https://github.com/advisories/ghsa-8wrv-pfvg-j383
- https://github.com/advisories/GHSA-6w73-x38p-26g5
- https://github.com/advisories/GHSA-g7cv-x9wx-38gx
- https://github.com/NLnetLabs/unbound/issues/994

## 参考项目与文献

- https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound.conf.html
- https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound-control.html
- https://unbound.docs.nlnetlabs.nl/en/latest/getting-started/configuration.html
- https://unbound.docs.nlnetlabs.nl/en/latest/use-cases/home-resolver.html
