# Pure-FTPd Server Configuration & Mandatory FTPS/Chroot Hardening Auditor

- **Batch**: `20270102-g54d` | **Slot**: `P05` | **Category**: `practical_real_demand` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
Real-demand static auditor for pure-ftpd.conf catching plaintext TLS!=2 (CWE-319), anonymous login/uploads (CWE-287/434), missing ChrootEveryone (CWE-22), weak SSLv2/SSLv3 ciphers (CWE-327), MinUID<1000 (CWE-250), and missing PassivePortRange. Verified against vulnerable (9 findings) and hardened (0 findings) fixtures.

## Reference Projects & Gap Analysis
1. Pure-FTPd Official Security & TLS Documentation
2. CIS Benchmark / Lynis FTP Hardening Checks
3. Mozilla SSL Configuration Generator

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/pureftpd_auditor.py fixtures/vulnerable.conf --json && python3 -m unittest tests/test_pureftpd_auditor.py -v
```
