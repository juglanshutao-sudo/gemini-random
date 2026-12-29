# Kubernetes Manifest Security & Resource Hygiene Auditor CLI (`k8s-manifest-sec-audit--gem5d7b--p05`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P05` | **Category**: `C`
- **Entrypoint**: `k8s_audit.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Zero-dependency Python CLI auditing multi-document Kubernetes workload YAML manifests for Pod Security Standards, unpinned tags, and missing resource limits/probes.

## Real-World Demand Evidence
Real-world engineering demand: Kubernetes Pod Security Standards violations (privileged containers, hostNetwork, root UID 0, :latest tags, missing resource limits) remain a top cause of cluster privilege escalation and OOM outages in CI/CD pipelines.

## Independent Review & V3 Iteration
Reviewer B caught CRITICAL crash on inline flow dicts ({ privileged: true }), ignored initContainers/ephemeralContainers, quoted colon list items, and runAsUser:0 override; all fixed in V3 (4/4 tests PASS).

## References
- [Kubernetes Pod Security Standards (Official Docs)](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
- [Checkov: Kubernetes Static Security Analysis](https://www.checkov.io/)
- [Polaris: Kubernetes Best Practices Validator](https://polaris.docs.fairwinds.com/)
