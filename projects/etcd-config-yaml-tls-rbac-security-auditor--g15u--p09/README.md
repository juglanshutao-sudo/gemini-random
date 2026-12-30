# etcd YAML 配置 TLS/mTLS 与 RBAC 安全审计器 (etcd.conf.yml Security Auditor)

- **批次 / 槽位**: `20261230-g15u` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

面向 Kubernetes 与分布式 KV 集群的 etcd.conf.yml 静态安全审计 CLI，自动检测明文 HTTP 监听、客户端/节点双向 mTLS 缺失、自签名 auto-tls、弱 TLS 版本/非 PFS 套件、不安全 auth-token/CORS/metrics 与 unsafe-no-fsync，输出 SARIF 2.1.0。

## 核心机制

兼容 YAML 列表与逗号分隔字符串两种配置格式，对嵌套安全块执行严格类型校验防崩溃，按块定位精确行号并覆盖 TLS、mTLS、RBAC token、指标端口与持久性安全规则。

## V2–V3 实测结果与验收结论

通过红队测试与 SARIF 2.1.0 验证：全面捕获 YAML 列表形式 http://0.0.0.0:2379、非 dict 类型的 client-transport-security: false、字符串形式弱套件 CBC_SHA256/TLS_RSA_WITH_*、auth-token: simple、通配符 CORS/metrics 与 unsafe-no-fsync，加固配置零误报。

## V2 独立对抗评审整改摘要

- 修复 CRITICAL 绕过：同时支持 YAML 列表与逗号分隔字符串形式的 URL 与 cipher-suites。
- 修复非 dict 安全块（如 client-transport-security: false）触发 AttributeError 崩溃的缺陷，改为输出 ETCD-PARSE-002 告警。
- 扩展 RBAC auth-token: simple、listen-metrics-urls 明文通配、cors: ['*'] 与 unsafe-no-fsync 规则，修正嵌套键行号定位并补齐 CLI/SARIF 测试。

## 真实需求证据

- https://github.com/advisories/GHSA-xg4h-6gfc-h4m8
- https://github.com/advisories/GHSA-q8m4-xhhv-38mg
- https://github.com/etcd-io/etcd/issues/19691
- https://github.com/advisories/GHSA-93mf-426m-g6x9
- https://github.com/etcd-io/etcd/issues/16802

## 参考项目与文献

- https://etcd.io/docs/v3.6/op-guide/security/
- https://etcd.io/docs/v3.6/op-guide/configuration/
- https://etcd.io/docs/v3.6/op-guide/authentication/rbac/
