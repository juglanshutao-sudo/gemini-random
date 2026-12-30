# Terraform .tfstate Cleartext Secret & Sensitive-Output Auditor

- **Project ID**: `terraform-state-secret-audit--gem13f2--p06`
- **Batch**: `20261230-gem-13f2` (`P06`)
- **Category**: `C` — 工程审计与开发工具
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Offline Terraform state v4 JSON security auditor detecting cleartext AWS keys, PEM private keys, GitHub classic/fine-grained PATs, DB URIs with embedded passwords, Stripe/Slack/GCP secrets, nested root output leaks, and cleartext sensitive_attributes.

## Real-Demand Evidence

Platform and cloud-security teams repeatedly suffer credential leaks because Terraform stores marked sensitive attributes in cleartext inside terraform.tfstate; an offline pre-audit scanner flags exposed outputs and credentials before remote-state migrations or PR reviews.

## How to Run

```bash
python3 tfstate_audit.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `tfstate_audit.py` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Recursively walked structured outputs.*.value dicts/lists, expanded SECRET_PATTERNS (GitHub fine-grained PAT, DB URIs with password, Stripe/Slack/GCP), suppressed TFS-002 false positives on public_key/kms_key_arn/key_id, guarded non-int versions, and added TFS-005 for cleartext sensitive_attributes.

## References

- [HashiCorp Terraform Documentation — Sensitive Data in State](https://developer.hashicorp.com/terraform/language/state/sensitive-data)
- [CIS Amazon Web Services Foundations Benchmark — Secrets & State Hygiene](https://www.cisecurity.org/benchmark/amazon_web_services)
- [OWASP Infrastructure as Code Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Infrastructure_as_Code_Security_Cheat_Sheet.html)
