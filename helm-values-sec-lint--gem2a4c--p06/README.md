# Offline Helm values.yaml & Chart.yaml Production Readiness & Security Linter CLI

- **Project ID**: `helm-values-sec-lint--gem2a4c--p06`
- **Batch**: `20261230-gem-2a4c` (`P06`, Category `C`)
- **Entrypoint**: `helm_lint.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Zero-dependency offline CLI auditing Kubernetes Helm values.yaml and Chart.yaml for mutable image tags, privileged/root containers, host namespace sharing, missing resources.limits, and hardcoded secrets.

## Real Demand Evidence
Platform engineering teams need fast offline pre-commit checks catching privileged pods, mutable :latest tags, and leaked secrets in Helm values before cluster deployment.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer B flagged inline comment false positives, non-nested limits: matching suppressing HLM007, missed compound secret keys (dbPassword/jwt_secret), and whitelisting literal 'changeme'.
- **V3**: Added quote-aware YAML inline comment stripping, indentation-tracked resources->limits nesting, compound secret key detection without whitelisting changeme, and passed 3/3 self-tests.

## Authoritative References
- [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
- [Helm Best Practices Guide](https://helm.sh/docs/chart_best_practices/)
- [Checkov / Kubescape Helm Security Policies](https://www.checkov.io/)
