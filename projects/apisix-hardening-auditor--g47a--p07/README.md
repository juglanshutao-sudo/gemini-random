# Apache APISIX & Ingress Controller Hardening Auditor (CVE-2026-156463 / CVE-2026-124719)

- **Batch / Slot**: `20270101-g47a` / `P07`
- **Category**: `E` | **Exploration R&D**: `False` | **Real-Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R4 (c_1a4383a1ffcf55ca Security Auditors QA)

## Overview
Zero-dependency offline YAML auditor for Apache APISIX (`config.yaml`) and APISIX Ingress Controller manifests, detecting CVE-2026-156463 (Ingress 2.0.0–2.2.0 secret disclosure), CVE-2026-124719 (APISIX < 3.20.0), default Admin API keys, unrestricted `0.0.0.0/0` Admin allowlists, and plaintext etcd endpoints with SARIF 2.1.0 output.

## Publicly Verifiable Real-Demand Evidence
- https://www.cve.org/CVERecord?id=CVE-2026-156463
- https://docs.api7.ai/security/advisories/CVE-2026-124719

## Verified V2/V3 Highlights
- 5 rules (APX-001..APX-005) auditing dual 2026 CVEs, default Admin API key (`edd1c9f034335f136f87ad84b625c8f1`), wildcard `allow_admin`, and HTTP etcd hosts.
- R4 V2 hardening: scoped `admin_key`/`allow_admin` blocks so unrelated `key:` or `0.0.0.0/0` entries do not false-positive; supports custom mirror registries and portless `http://etcd` URIs.

## Reference Projects & Gap Analysis
- **[APISIX Helm Chart Linter](https://github.com/apache/apisix-helm-chart)** — Gap: Validates Kubernetes YAML schema only; does not flag default APISIX Admin API keys, wildcard allowlists, or CVE-2026-156463/124719 version ranges.
- **[kube-linter (StackRox)](https://github.com/stackrox/kube-linter)** — Gap: Focuses on generic Pod security contexts rather than APISIX-specific `deployment.admin` and `etcd.host` TLS configurations.
- **[Datree](https://github.com/datreeio/datree)** — Gap: Requires custom Rego policies to inspect APISIX Admin key entropy and dual-CVE image tags.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
