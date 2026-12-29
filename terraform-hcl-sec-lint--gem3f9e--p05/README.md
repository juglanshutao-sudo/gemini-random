# Offline Terraform HCL Security & Cloud Hygiene Linter CLI (`terraform-hcl-sec-lint--gem3f9e--p05`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P05` · **Category**: `C`
- **Entrypoint**: `tf_lint.py` · **Independent Reviews**: `1`

## Overview
Zero-dependency Python CLI auditing Terraform .tf files for hardcoded AWS keys/secrets, public S3 ACLs, 0.0.0.0/0 SSH/RDP security groups, unencrypted EBS/RDS, and wildcard IAM policies.

## Real-World Demand Evidence
Real-world engineering demand: Misconfigured Terraform IaC (0.0.0.0/0 SSH ingress, public S3 ACLs, unencrypted RDS/EBS, wildcard IAM policies, and hardcoded secrets) is a leading driver of cloud security incidents caught in pre-commit/CI gates.

## Independent Audit & V3 Iteration
Reviewer B caught 2 MAJOR bugs: regex ingress extraction broke on braces inside string literals, and TF008 missed HCL jsonencode Action=['*'] arrays; V3 added a string-aware balanced-brace subblock extractor, HCL/JSON list IAM matching, CLI exit code 2, and 3/3 regression tests.

## References
- [HashiCorp Terraform HCL Language Specification](https://developer.hashicorp.com/terraform/language)
- [Trivy (formerly tfsec): Infrastructure-as-Code Security Scanner](https://trivy.dev/)
- [Checkov: Static Code Analysis for Terraform](https://www.checkov.io/)
