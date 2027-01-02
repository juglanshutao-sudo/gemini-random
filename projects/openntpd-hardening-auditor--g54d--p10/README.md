# OpenNTPD ntpd.conf HTTPS Constraints, Listen & Upstream Hardening Auditor

- **Batch**: `20270102-g54d` | **Slot**: `P10` | **Category**: `practical_real_demand` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
Real-demand static auditor for OpenNTPD ntpd.conf catching wildcard listen on * amplification risk (CWE-406), missing/plaintext HTTPS constraint anchors against time-spoofing (CWE-345/319), single-upstream falseticker vulnerability, and TEST-NET placeholder IPs.

## Reference Projects & Gap Analysis
1. OpenBSD ntpd.conf(5) Manual
2. OpenNTPD HTTPS Constraints Security Architecture
3. CISA NTP Amplification Mitigation Advisory

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/openntpd_auditor.py fixtures/vulnerable.conf --json && python3 -m unittest tests/test_openntpd_auditor.py -v
```
