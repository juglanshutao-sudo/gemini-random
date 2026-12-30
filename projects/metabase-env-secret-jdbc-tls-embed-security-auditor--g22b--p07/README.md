# Metabase .env / .properties Security Auditor

- **Batch**: `20261230-g22b` | **Slot**: `P07` | **Domain**: `C` | **Status**: `V3`
- **Type**: Real-Demand Security Auditor
- **Remote Push**: `completed_local_pending_remote_push`

## Verified References
- https://www.metabase.com/docs/latest/configuring-metabase/environment-variables
- https://www.metabase.com/docs/latest/databases/encrypting-details-at-rest
- https://www.metabase.com/docs/latest/installation-and-operation/security-best-practices-self-hosting

## Demand Evidence
- https://vulnerability.circl.lu/vuln/CVE-2023-38646
- https://www.ox.security/blog/3-years-later-cve-2023-38646-still-haunts-thousands-of-metabase-deployments/
- https://www.jpcert.or.jp/at/2026/at260023.html

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests -p "test_*.py"`): **PASS**
- Independent adversarial review & V2 remediation logged in `docs/review_log.md`.
