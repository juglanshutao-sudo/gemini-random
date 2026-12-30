# HashiCorp Consul HCL/JSON ACL、Gossip 加密与 TLS 安全配置审计器

- **批次 / 槽位**: `20261230-g16v` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

离线静态安全审计 CLI，同时解析 HashiCorp Consul JSON 与 HCL 代理配置文件，检测 ACL 未启用或默认放行、Gossip 密钥缺失/长度不合法、TLS 双向认证缺失或弱协议版本、HTTP API 通配暴露及远程脚本检查 RCE 风险，输出 Text/JSON/SARIF 2.1.0 报告。

## 核心机制

内置轻量递归下降 HCL 解析器与 JSON 双模解析，采用严格布尔值解析防字符串 'false' 绕过，支持多地址 client_addr 拆分、addresses.http 联合检查、tls.defaults/internal_rpc/https 分层合并与 Base64 16/24/32 字节 Gossip 密钥校验。

## V2–V3 实测结果与验收结论

全部红队绕过与加固单测通过（2/2 OK），支持 HCL/JSON 双格式与 SARIF 2.1.0 输出，零崩溃处理 tls.internal_rpc: null 等畸形嵌套。

## V2 独立对抗评审整改摘要

- 新增内置递归下降 HCL 解析器，消除 V1 遇到真实 .hcl 配置直接报解析失败并跳过全部安全规则的 P0 缺陷。
- 引入严格 _is_true() 解析防御字符串 'false' 绕过，修复非 dict 嵌套导致 AttributeError 崩溃。
- 支持多地址 client_addr 拆分与 addresses.http 联检，新增 tls_min_version 弱协议与 Base64 32 字节 Gossip 密钥强度校验。

## 真实需求证据

- https://github.com/advisories/GHSA-3x54-387h-9662
- https://github.com/advisories/GHSA-27m6-255m-6q58
- https://github.com/advisories/GHSA-924q-7grr-82mf
- https://github.com/hashicorp/consul/issues/21929
- https://github.com/hashicorp/consul/issues/22234

## 参考项目与文献

- https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/encryption
- https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/tls
- https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/general
- https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/acl
