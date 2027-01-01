# Trigger.dev Self-Hosted Docker Compose Hardening Auditor (CVE-2026-114087)

- **Batch / Slot**: `20270101-g47a` / `P05`
- **Category**: `E` | **Exploration R&D**: `False` | **Real-Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R4 (c_1a4383a1ffcf55ca Security Auditors QA)

## Overview
Zero-dependency offline security auditor for self-hosted Trigger.dev Docker Compose and .env deployments, detecting CVE-2026-114087 vulnerable versions (< 4.5.6), hardcoded MAGIC_LINK_SECRET, unset WHITELISTED_EMAILS, unauthenticated Redis/Postgres/ClickHouse endpoints, and exposed DB ports with SARIF 2.1.0 output.

## Publicly Verifiable Real-Demand Evidence
- https://nvd.nist.gov/vuln/detail/CVE-2026-114087

## Verified V2/V3 Highlights
- 6 security rules (TRG-001..TRG-006) mapped to CVE-2026-114087 with JSON & SARIF 2.1.0 output.
- R4 V2 hardening: comment-aware parsing, prerelease semver handling, scoped port-exposure check, RFC 3986 REDIS_URL authority parsing, multi-occurrence secret preservation, mutually exclusive CLI flags, and graceful file/UTF-8 error handling.

## Reference Projects & Gap Analysis
- **[Trivy (Aqua Security)](https://github.com/aquasecurity/trivy)** — Gap: General-purpose IaC/CVE scanner; lacks dedicated Trigger.dev self-hosted Compose semantic rules for MAGIC_LINK_SECRET and WHITELISTED_EMAILS.
- **[Checkov (Bridgecrew)](https://github.com/bridgecrewio/checkov)** — Gap: Broad Terraform/Compose policy framework without Trigger.dev CVE-2026-114087 application-layer secret & Redis URI authority checks.
- **[Dockle](https://github.com/goodwithtech/dockle)** — Gap: Audits container images rather than multi-service Docker Compose environment and secret hygiene.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
