# Apache Tomcat server.xml Hardening Auditor (CVE-2026-136824 / 101296 / 103119)

- **Batch**: `20270101-g50a` | **Slot**: `P05` | **Category**: `E` | **Track**: `real_demand` | **Stage**: `V3`

## Overview

Offline static auditor for Apache Tomcat server.xml detecting unpatched CVE-2026-136824 (WebSocket permessage-deflate), CVE-2026-101296 (JNDIRealm SASL), CVE-2026-103119 (AJP response confusion), and insecure shutdown/AJP/TLS configs with JSON and SARIF 2.1.0 output.

## Real-Demand Evidence (Publicly Verifiable 2026 CVEs)

- [NVD CVE-2026-136824 (Apache Tomcat WebSocket permessage-deflate)](https://nvd.nist.gov/vuln/detail/CVE-2026-136824)
- [WingArc / Apache Tomcat 2026 Security Advisory (CVE-2026-101296 / CVE-2026-103119)](https://cs.wingarc.com/en/news/000027054)

## Reference Projects & Gap Analysis

- [CIS Apache Tomcat Benchmark](https://www.cisecurity.org/benchmark/apache_tomcat): PDF checklist; our CLI automates offline XML checks with CI-ready SARIF 2.1.0 exit codes.
- [Lynis](https://cisofy.com/lynis/): Host-level UNIX auditor requiring root/local runtime; our tool audits `server.xml` statically in CI/CD.
- [Trivy Misconfiguration Scanner](https://trivy.dev/): Broad IaC/container scanner; lacks Tomcat-specific 2026 AJP/JNDIRealm/WebSocket XML hardening rules.

## Key Verification & Empirical Findings (V2 -> V3)

Detects 4/4 insecure findings (`rc=2`, 4 SARIF rules) on vulnerable `server.xml` samples and 0 findings (`rc=0`) on hardened configs, including V2 protections against XML comment version spoofing, EOL 10.0.x branches, and whitespace-padded `secretRequired`.

## Independent Adversarial Review & V2 Remediation Summary

- R4 (Security Auditors QA): Found P0 wrong default AJP bind address (`0.0.0.0` instead of `127.0.0.1`) and XML comment version spoofing; P1 whitespace `secretRequired`, omitted `<Server port>`, EOL `10.0.x`, shared `parse_version` (`rc1` / distro `-1`), IPv6 wildcard (`0:0:0:0:0:0:0:0`), and SARIF `tool.driver.rules`. All remediated and unit-tested in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 src/auditor.py examples/insecure_server.xml --format sarif
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
