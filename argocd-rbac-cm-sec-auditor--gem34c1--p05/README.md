# P05 — Argo CD (argocd-cm / argocd-rbac-cm) 权限与安全配置审计器

- **项目 ID**：`argocd-rbac-cm-sec-auditor--gem34c1--p05`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`argocd_auditor.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

静态审计多文档 Kubernetes ConfigMap（argocd-cm / argocd-rbac-cm），覆盖 policy.default: role:admin、policy.csv 部分通配/exec/宽泛管理员组绑定、匿名访问、内置 admin、pod exec、Dex 硬编码明文 clientSecret 及引号包裹的 insecure: true。

## 真实需求证据

Kubernetes GitOps 生产集群中，argocd-rbac-cm 误配 policy.default: role:admin 或 applications 通配写权限以及 argocd-cm 明文提交 Dex OIDC clientSecret 是集群级提权的高频根因。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`argocd_auditor.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 发现 2 项 MAJOR 与 2 项 MINOR：ARGO-002 漏检部分通配规则（如 applications, *, */*）与宽泛 role:admin 组绑定；ARGO-006 放过以 $ 开头明文密码；ARGO-007 漏检引号包裹的 insecure: "true" 且未过滤注释。
- **V3**：V3 全面升级 RBAC 规则检测、收紧 ARGO_SECRET_REF_RE 为 $secret.key/${ENV}、剥离 YAML 注释并支持引号布尔值及 with open()，复验 --self-test 2/2 PASSED。

## 权威参照

- [Argo CD Official Documentation — RBAC Configuration](https://argo-cd.readthedocs.io/en/stable/operator-manual/rbac/)
- [Argo CD Security Considerations & Hardening Guide](https://argo-cd.readthedocs.io/en/stable/operator-manual/security/)
- [CNCF TAG Security — GitOps Security Best Practices](https://tag-security.cncf.io/)
