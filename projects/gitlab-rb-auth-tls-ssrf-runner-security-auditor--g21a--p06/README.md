# GitLab Omnibus gitlab.rb 离线安全配置审计器

- **批次 / 槽位**: `20261230-g21a` / `P06`
- **分类**: `C` ｜ **探索研发**: `False` ｜ **真实需求**: `True`
- **入口**: `src/auditor.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

离线审计 GitLab gitlab.rb，剥离 Ruby 块注释与行尾注释后检测明文 external_url、Webhook 本地请求 SSRF、旧版 TLS、Prometheus 通配监听与 Runner 特权模式。

## 核心机制

引号感知注释剥离器配合兼容括号/等号/括号内空白与逗号分隔 ssl_protocols 的正则规则集。

## V2 基准与测试结果

通过 Ruby 语法变体绕过与块注释忽略单测。

## V2 独立对抗评审整改摘要

- 剥离 =begin...=end 块注释与引号外 # 注释，兼容括号与大小写变体。
- 新增 gitlab_runner privileged 检测与 --fail-on 退出门禁。

## 公开可核验真实需求证据

- https://zeropath.com/blog/gitlab-cve-2025-6454-ssrf-webhook-summary
- https://www.security-next.com/174431
- https://cert.europa.eu/publications/security-advisories/2025-020/
- https://www.hkcert.org/security-bulletin/gitlab-multiple-vulnerabilities_20250815

## 参考项目与文献

- https://docs.gitlab.com/security/hardening_configuration_recommendations/
- https://docs.gitlab.com/omnibus/settings/ssl/
- https://docs.gitlab.com/omnibus/settings/nginx/
- https://docs.gitlab.com/security/webhooks/
