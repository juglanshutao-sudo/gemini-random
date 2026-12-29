# Terraform HCL IAM Blast-Radius & Policy Linter CLI

- **Batch / Slot**: `20261230-g4d2` / `P08`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/tf_iam_linter.py`
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Static HCL & embedded JSON IAM policy linter identifying wildcard actions/resources, privilege escalation verbs, and inverted `NotAction`/`not_actions` allow statements.

## Core Mechanism

String-aware HCL comment stripper (`#`, `//`, `/* */`) and balanced brace parser that distinguishes `Allow` vs `Deny` statements and flags `not_actions` / `NotAction` blast radius.

## V2 Adversarial Review Fixes

- Added HCL comment stripper (`#`, `//`, `/* */`) and string-aware brace matching so commented-out blocks or braces inside strings do not trigger false positives.
- Skipped pure `Deny` statements when flagging wildcard actions/resources.
- Added detection for `not_actions` / `NotAction` on `Allow` statements.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://github.com/terraform-linters/tflint/issues/1929
- https://github.com/bridgecrewio/checkov/issues/5305
- https://github.com/aquasecurity/trivy/issues/5040
