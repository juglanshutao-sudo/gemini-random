# OpenBao HCL/JSON Server Configuration Hardening Auditor (CVE-2026-104088)

- **Batch / Slot**: `20270101-g47a` / `P06`
- **Category**: `E` | **Exploration R&D**: `False` | **Real-Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R4 (c_1a4383a1ffcf55ca Security Auditors QA)

## Overview
Zero-dependency offline HCL/JSON hardening auditor for OpenBao server configurations targeting CVE-2026-104088 / GHSA-rh46-vc3j-w2w3 (< 2.6.2), plaintext listeners (`tls_disable`), `disable_mlock`, insecure `api_addr`, and unauthenticated telemetry endpoints with SARIF 2.1.0 output.

## Publicly Verifiable Real-Demand Evidence
- https://nvd.nist.gov/vuln/detail/CVE-2026-104088

## Verified V2/V3 Highlights
- 5 rules (BAO-001..BAO-005) covering CVE-2026-104088 version floor, TLS listener enforcement, mlock, HTTPS api_addr, and telemetry auth.
- R4 P0 fix: quote-aware HCL lexer preserves `https://` URLs while stripping `//`, `#`, and `/* ... */` block comments; supports JSON booleans and avoids false positives on exporter comments.

## Reference Projects & Gap Analysis
- **[HashiCorp Vault / OpenBao Policy Tools](https://openbao.org/docs/configuration/)** — Gap: Validates HCL syntax at startup but does not run offline CI security hardening audits or emit SARIF 2.1.0 reports.
- **[tfsec / Trivy Config](https://github.com/aquasecurity/trivy)** — Gap: Targets Terraform HCL rather than OpenBao server daemon HCL/JSON operational hardening rules.
- **[KICS (Checkmarx)](https://github.com/Checkmarx/kics)** — Gap: Heavy Go/Rego engine without OpenBao 2.6.2 CVE-2026-104088 inline auth/workflow configuration checks.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
