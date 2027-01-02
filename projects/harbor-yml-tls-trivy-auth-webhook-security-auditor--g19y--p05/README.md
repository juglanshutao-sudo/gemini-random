# Harbor harbor.yml TLS、Trivy、初始口令与内部通信安全审计器

- **槽位 / 批次**: `P05` / `20261230-g19y`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计容器镜像仓库 Harbor 的 harbor.yml 配置文件，检测默认/弱 harbor_admin_password 与数据库口令、未启用 https 或 internal_tls、弱/过旧 TLS 协议、缺失或明文 external_url 与 Trivy 扫描安全配置，输出 Text/JSON/SARIF 2.1.0。

## 核心机制

采用安全 YAML 解析与显式布尔/空值归一化，防止 YAML 1.1 真值歧义或空节点导致误判，并覆盖内部 TLS 与外部 HTTPS 双层传输安全。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，精准检出 Harbor12345 默认口令、null/空字段绕过、https 与 internal_tls 关闭、http:// external_url 与 Trivy 跳过校验项，加固配置零误报。

## V2 独立对抗评审整改摘要

- 补齐 YAML null/空映射与非标准布尔字符串的显式归一化，消除解析异常与漏报。
- 强化 internal_tls、https 证书路径与 Trivy skip_update/insecure 校验规则。

## 公开可核验需求证据

- https://nvd.nist.gov/vuln/detail/CVE-2026-4404
- https://nvd.nist.gov/vuln/detail/CVE-2026-92770
- https://github.com/golang/vulndb/issues/4876
- https://nvd.nist.gov/vuln/detail/cve-2025-30086
- https://github.com/goharbor/harbor/issues/18733

## 参考项目与文献

- https://goharbor.io/docs/edge/install-config/configure-yml-file/
- https://goharbor.io/docs/main/install-config/configure-internal-tls/
- https://goharbor.io/docs/main/install-config/configure-https/
- https://goharbor.io/docs/2.16.0/install-config/
