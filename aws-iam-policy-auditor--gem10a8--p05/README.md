# Offline AWS IAM Policy JSON Least-Privilege & Escalation Auditor CLI (`P05`)

- **Project ID**: `aws-iam-policy-auditor--gem10a8--p05`
- **Batch**: `20261230-gem-10a8` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `iam_audit.py`
- **Independent Reviews**: `1`
## Overview
Zero-dependency offline CLI auditing AWS IAM Policy JSON for wildcard actions/resources (including glob/partial wildcards), 21+ privilege-escalation actions, NotAction/NotResource/NotPrincipal, and trivial Condition bypasses.

## Real-World Demand Evidence
Cloud security teams routinely need zero-network CI/CD static checks for IAM privilege escalation (Rhino Security Labs 21+ escalation paths) and wildcard policies before Terraform/CloudFormation apply.

## V2 Independent Review -> V3 Fixes
CRITICAL V2 security hardening: added fnmatch glob matching for partial wildcards (iam:Pass*, s3:Get*), broad ARN resource wildcards, expanded escalation action list, meaningful Condition validator, and NotPrincipal checks.

## Authoritative References
- [AWS IAM Policy Evaluation Logic & Security Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [AWS IAM Access Analyzer Policy Checks](https://docs.aws.amazon.com/IAM/latest/UserGuide/access-analyzer-policy-validation.html)
- [Rhino Security Labs — AWS IAM Privilege Escalation Methods](https://rhinosecuritylabs.com/aws/aws-privilege-escalation-methods-mitigation/)
