# Kubernetes Ingress-NGINX 注解与 ConfigMap 安全审计器

- **批次 / 槽位**: `20261230-g13s` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

面向 Kubernetes Ingress-NGINX YAML 清单（Ingress 与 ConfigMap）的安全审计 CLI，重点检测 CVE-2025-1974 相关危险 snippet 注入、`ssl-redirect` 关闭、`proxy-ssl-verify: off`、宽泛 CORS 与云元数据 SSRF 转发目标。

## 核心机制

多文档 YAML 解析兼容 YAML 1.1 布尔陷阱（如未加引号的 `off`/`no` 被解析为 `False`），结合 `urllib.parse.urlparse` 精确核验 `auth-url`/`proxy-pass` 的 AWS/GCP 元数据端点与多源 CORS 列表中的通配符 `*`，支持 SARIF 2.1.0 集成。

## V2–V3 实测结果与验收结论

全部 V2 红队用例测试 PASS：成功捕获 YAML 1.1 未引号 `proxy-ssl-verify: off`（`False`）、逗号分隔多源 CORS 中的 `*`、AWS/GCP 云元数据 `urlparse` SSRF 及 `server-snippet`/`configuration-snippet` 注入风险，SARIF 2.1.0 与 `--fail-on` 全部通过。

## V2 独立对抗评审整改摘要

- 修复 YAML 1.1 布尔类型陷阱，将未加引号的 `off`/`false`/`no` 统一纳入布尔注解求值，消除 `proxy-ssl-verify: off` 漏报。
- 增强多源 CORS 列表通配符检测，并使用 `urlparse` 精准识别 `auth-url` 中的 AWS（169.254.169.254）与 GCP（metadata.google.internal）SSRF 目标。
- 补齐 SARIF 2.1.0 报告、`--fail-on` 退出门禁与非法/缺失文件退出码 2 处理。

## 真实需求证据

- https://github.com/kubernetes/ingress-nginx/issues/14008
- https://github.com/kubernetes/ingress-nginx/issues/13804
- https://github.com/kubernetes/ingress-nginx/issues/12648
- https://github.com/kubernetes/ingress-nginx/issues/12625
- https://github.com/kubernetes/ingress-nginx/issues/11990

## 参考项目与文献

- https://kubernetes.io/blog/2025/03/24/ingress-nginx-cve-2025-1974/
- https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/
- https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/configmap/
- https://kubernetes.github.io/ingress-nginx/user-guide/miscellaneous/
