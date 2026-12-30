# Prometheus prometheus.yml 抓取 TLS、凭据、Relabel 与 Remote Write 安全审计器

- **槽位 / 批次**: `P05` / `20261230-g20z`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线静态审计 Prometheus prometheus.yml 配置，检测 scrape_configs / remote_write / remote_read / alertmanagers / http_sd_configs 中的明文凭据（basic_auth/bearer_token/authorization/oauth2 client_secret）、insecure_skip_verify、明文 HTTP 抓取与远程写入、空 tls_config 伪 mTLS 及 relabel_configs 协议降级/云元数据 SSRF 重写，输出 Text/JSON/SARIF 2.1.0。

## 核心机制

采用安全 YAML 解析与字符串布尔归一化，校验 remote_write 真实 mTLS（必须同时含 cert_file 与 key_file）并深度扫描 relabel_configs 与 metric_relabel_configs 中的 __scheme__/__address__ 篡改。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，成功拦截字符串布尔 "true" 绕过、空 tls_config: {} 假 mTLS、relabel __address__ 指向 169.254.169.254 与 __scheme__ 降级 http 及明文 http_sd_configs，加固配置零误报且 SARIF 2.1.0 合法。

## V2 独立对抗评审整改摘要

- 归一化 YAML 字符串布尔（"true"/"1"）并要求 remote_write mTLS 同时具备 cert_file 与 key_file。
- 新增 relabel_configs / metric_relabel_configs 协议降级与元数据 SSRF 审计，以及 http_sd_configs 与 alerting.alertmanagers 凭据/TLS 检查。

## 公开可核验需求证据

- https://github.com/advisories/GHSA-8rm2-7qqf-34qm
- https://github.com/prometheus/prometheus/security/advisories/GHSA-wg65-39gg-5wfj
- https://github.com/advisories/ghsa-597x-6fqq-75wr
- https://www.cve.org/CVERecord?id=CVE-2026-42151
- https://github.com/prometheus/prometheus/issues/12750

## 参考项目与文献

- https://prometheus.io/docs/prometheus/latest/configuration/configuration/
- https://prometheus.io/docs/prometheus/latest/configuration/https/
- https://prometheus.io/docs/guides/tls-encryption/
- https://prometheus.io/docs/operating/security/
