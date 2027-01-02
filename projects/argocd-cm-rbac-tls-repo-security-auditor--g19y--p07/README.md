# Argo CD argocd-cm / argocd-rbac-cm 匿名访问、RBAC 提权与明文仓库审计器

- **槽位 / 批次**: `P07` / `20261230-g19y`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线扫描 Argo CD Kubernetes ConfigMap（argocd-cm 与 argocd-rbac-cm）多文档 YAML，按 ConfigMap 名称严格分作用域检测 users.anonymous.enabled、exec.enabled、accounts.admin 未禁用、policy.default=role:admin 与 CSV 策略中通配 allow 提权规则，输出 SARIF 2.1.0。

## 核心机制

支持多文档 YAML（---）与 ConfigMap metadata.name 精确作用域隔离，并使用标准 csv 解析器审计 policy.csv 的 p/g 权限行，避免正则误判与跨文档污染。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，精准识别多文档 YAML 中 argocd-cm 匿名/exec/http url 风险以及 argocd-rbac-cm 的 role:admin 默认策略与通配 CSV 提权规则，加固清单零误报。

## V2 独立对抗评审整改摘要

- 按 ConfigMap metadata.name 严格区分 argocd-cm 与 argocd-rbac-cm 规则作用域。
- 改用 CSV 语义解析 policy.csv，支持引号与空白变体并精准识别通配权限授予。

## 公开可核验需求证据

- https://github.com/golang/vulndb/issues/5618
- https://nvd.nist.gov/vuln/detail/cve-2024-37152
- https://nvd.nist.gov/vuln/detail/CVE-2024-31989
- https://nvd.nist.gov/vuln/detail/CVE-2023-23947

## 参考项目与文献

- https://argo-cd.readthedocs.io/en/stable/operator-manual/security/
- https://argo-cd.readthedocs.io/en/stable/operator-manual/tls/
- https://argo-cd.readthedocs.io/en/stable/operator-manual/rbac/
- https://argo-cd.readthedocs.io/en/stable/operator-manual/argocd-rbac-cm-yaml/
- https://argo-cd.readthedocs.io/en/stable/operator-manual/user-management/
