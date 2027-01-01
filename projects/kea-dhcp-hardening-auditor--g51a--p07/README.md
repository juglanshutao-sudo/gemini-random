# ISC Kea DHCP Configuration Hardening & CVE-2026-3608 Auditor (JSON + SARIF 2.1.0)

> Batch `20270102-g51a` · Slot `P07` · Category `E` · Status `V3`

Offline JSON/JSONC auditor for ISC Kea DHCP configurations detecting CVE-2026-3608 vulnerable branches (including 2.7-2.9 dev & prerelease tags), unauthenticated control agents, plaintext HA listeners, and missing client allowlists.

## Publicly Verifiable Real-Demand Evidence
- CVE-2026-3608 (ISC Kea 2.6.0-2.6.4 & 3.0.x stack overflow DoS via API socket or HA listener): https://www.suse.com/security/cve/CVE-2026-3608.html
- Rapid7 Vulnerability DB CVE-2026-3608: https://www.rapid7.com/db/vulnerabilities/cve-2026-3608/

## Key Findings & Verification
- **Outcome**: Detects all 5 insecure Kea DHCP findings on sample kea.json (rc=2, 5 SARIF rules/results) with full JSONC // and /* */ comment support.
- **Automated Verification**: `2/2 unittest + SARIF 2.1.0 CLI rc=2`
- **Adversarial Review & V2 Remediation**: Audited by R4 Security QA. V2 added JSONC comment stripping, guarded malformed HA parameters: null against AttributeError, fixed -rc1 prerelease truncation, and covered 2.7-2.9 dev branches and empty clients lists; 2/2 unit tests & SARIF smoke test pass.

## Reference Projects & Gap Analysis
- **[ISC Kea ARM (Control Agent & HA)](https://kea.readthedocs.io/en/latest/arm/agent.html)**: Kea ARM documents TLS/auth flags manually; our tool audits real JSONC Kea configs with comment stripping and SARIF 2.1.0 output.
- **[ISC Security Advisories](https://kb.isc.org/docs/aa-00913)**: Advisories require manual version/config correlation; our CLI automates branch/prerelease checking and HA parameter null-safety.
- **[Checkov JSON/IaC Policies](https://www.checkov.io/)**: Checkov lacks native ISC Kea DHCP control-agent and HA-hook security rules.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
