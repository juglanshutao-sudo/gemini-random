# P06 · Kubernetes RBAC Least-Privilege Static Security Auditor

- **Project ID**: `k8s-rbac-least-priv-lint--gem12e7--p06`
- **Batch**: `20261230-gem-12e7` | **Category**: `C (工程审计与开发工具)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `rbac_audit.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Kubernetes platform security teams need fast pre-merge CI linters to catch privilege-escalation paths (wildcards, secrets read, pods/exec, pods/deployments creation, serviceaccounts/token, nonResourceURLs) before manifests hit production clusters.

## Overview
Zero-dependency Python CLI auditing Kubernetes Role/ClusterRole/RoleBinding/ClusterRoleBinding YAML/JSON manifests across 8 security rules (RBAC-001..008), detecting wildcard verbs/resources, secrets exposure, pods/exec & wildcard subresources, cluster-admin & system:masters bindings, indirect escalation vectors, and dangerous nonResourceURLs.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `rbac_audit.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 1 independent read-only subagent review(s).
- **V3**: Added RBAC-007 (indirect privilege escalation via pods, deployments, roles, clusterrolebindings, serviceaccounts/token, */proxy, admission webhooks, CSR approval) and RBAC-008 (nonResourceURLs * or /debug/pprof*); added wildcard subresource matching (pods/*, */exec), system:serviceaccounts:* & system:masters detection, and null-safe dict access.

## Authoritative References
- [Kubernetes Official Documentation — Using RBAC Authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)
- [Kubernetes Security Best Practices — RBAC Good Practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/)
- [CNCF / Fairwinds rbac-lookup & Kubiscan Privilege Escalation Taxonomy](https://github.com/cyberark/KubiScan)
