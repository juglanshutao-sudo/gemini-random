# Matrix Synapse homeserver.yaml 离线安全配置审计器

- **批次 / 槽位**: `20261230-g21a` / `P08`
- **分类**: `C` ｜ **探索研发**: `False` ｜ **真实需求**: `True`
- **入口**: `src/auditor.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

离线扫描 Matrix Synapse homeserver.yaml，校验开放注册、联邦 TLS 证书校验、访客访问、url_preview SSRF 黑名单 CIDR 覆盖完整性、macaroon 密钥长度及监听器通配暴露。

## 核心机制

字符串/布尔宽容转换与 ipaddress 子网覆盖校验（确保回环、链路本地与 RFC1918 五大网段均被覆盖），并解析展开型 IPv6 通配地址。

## V2 基准与测试结果

通过 YAML 类型混淆、不完整 SSRF 黑名单、空白密钥与展开型 IPv6 监听绕过单测。

## V2 独立对抗评审整改摘要

- 严格检查五大私网/回环/链路本地 CIDR 覆盖。
- 兼容字符串布尔、处理 YAML 错误、检测 allow_guest_access 与 --fail-on。

## 公开可核验真实需求证据

- https://github.com/element-hq/synapse/security/advisories
- https://nvd.nist.gov/vuln/detail/CVE-2025-30355
- https://nvd.nist.gov/vuln/detail/CVE-2024-37302
- https://nvd.nist.gov/vuln/detail/cve-2023-32683
- https://app.opencve.io/cve/?product=synapse&vendor=matrix

## 参考项目与文献

- https://element-hq.github.io/synapse/latest/usage/configuration/config_documentation.html
- https://element-hq.github.io/synapse/v1.127/usage/configuration/config_documentation.html?highlight=macaroon_secret_key
- https://element-hq.github.io/synapse/v1.120/upgrade.html
- https://element-hq.github.io/synapse/latest/reverse_proxy.html?ref=lipown.cz
