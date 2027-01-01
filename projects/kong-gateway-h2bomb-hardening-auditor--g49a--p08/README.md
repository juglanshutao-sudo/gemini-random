# Kong Gateway HTTP/2 Bomb Hardening Auditor (CVE-2026-49975 / CVE-2026-47774)

- **Batch / Slot**: `20270101-g49a` / `P08`
- **Category**: `E` | **Exploration**: `False` | **Real Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency offline security auditor for `kong.conf` detecting CVE-2026-49975 / CVE-2026-47774 (Kong Enterprise/AI Gateway 3.14.0.0..3.14.0.5 HTTP/2 Bomb DoS), exposed Admin API listeners across IPv4/IPv6 wildcards (`0.0.0.0`, `*`, `[::]`, `:::`, `[::0]`), and weak credentials, emitting JSON and SARIF 2.1.0.

## Public Real-Demand Evidence (2026 CVE)
- https://developer.konghq.com/support/security/security-advisory-cve-2026-49975/

## Reference Projects & Gap Analysis
- [decK (Kong Declarative CLI)](https://github.com/Kong/deck) — **Gap**: Manages Kong declarative entities (`kong.yaml`) rather than auditing `kong.conf` listener exposure and CVE-2026-49975 version posture.
- [Kong Ingress Controller](https://github.com/Kong/kubernetes-ingress-controller) — **Gap**: Kubernetes controller for routing resources without offline `kong.conf` security auditing or SARIF 2.1.0 output.
- [Kube-bench / CIS Benchmarks](https://github.com/aquasecurity/kube-bench) — **Gap**: Cluster-level CIS checker without Kong Gateway `*_listen` IPv4/IPv6 wildcard or HTTP/2 Bomb CVE rules.

## V2 Verified Highlights & Remediation
- Detects CVE-2026-49975 / CVE-2026-47774 (CVSS 4.0 7.7) across Kong 3.14.0.0..3.14.0.5 (including 3.14.0.6-rc1 prereleases) when `*_listen` enables `http2`.
- R4 V2 hardening: full IPv4/IPv6 wildcard listener detection (`0.0.0.0`, `*:<port>`, `:::<port>`, `[::]`, `[::0]`), quote-aware inline `#` comment stripping, and last-write-wins key resolution.
- Emits JSON and SARIF 2.1.0 with exit code 2 on findings and 0 on hardened configs.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/auditor.py samples/insecure_kong.conf --format sarif
```

## Review & Verification
- **Adversarial Review**: R4 (Security Auditors QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
