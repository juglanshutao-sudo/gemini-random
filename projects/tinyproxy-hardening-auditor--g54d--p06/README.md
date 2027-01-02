# Tinyproxy Forward Proxy ACL & ConnectPort Hardening Auditor

- **Batch**: `20270102-g54d` | **Slot**: `P06` | **Category**: `practical_real_demand` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
Real-demand static auditor for tinyproxy.conf catching open-proxy Allow 0.0.0.0/0 (CWE-284), wildcard Listen 0.0.0.0, root privilege execution (CWE-250), non-443 ConnectPort SSRF pivoting (CWE-918), Via header leakage, and unbounded MaxClients.

## Reference Projects & Gap Analysis
1. Tinyproxy Official Manual (tinyproxy.conf)
2. OWASP SSRF Prevention Cheat Sheet
3. CIS Linux Network Proxy Hardening Guidelines

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/tinyproxy_auditor.py fixtures/vulnerable.conf --json && python3 -m unittest tests/test_tinyproxy_auditor.py -v
```
