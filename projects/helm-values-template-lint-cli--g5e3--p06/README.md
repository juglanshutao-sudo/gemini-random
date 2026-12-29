# Helm Chart Values & Template Static Lint CLI

- **Batch / Slot**: `20261230-g5e3` / `P06`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/helm_auditor.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Offline Helm chart static auditor validating .Values references across nested template subdirectories against deep-merged values.yaml + -f override files, alongside deprecated Kubernetes apiVersion checks.

## Core Mechanism

Recursive _deep_merge for -f overrides (including null key deletion), recursive rglob over .yaml/.yml/.tpl templates, Go-template comment stripping, and expanded deprecated Kubernetes apiVersion catalog.

## Verified Results & Findings

Catches undefined .Values keys, typoed nested paths after multi-file -f merges, and removed/deprecated Kubernetes APIs (e.g., extensions/v1beta1, policy/v1beta1, batch/v1beta1) before cluster deployment.

## V2 Adversarial Review Remediation

- Replaced shallow dict update with recursive _deep_merge supporting Helm null-deletes-key semantics for -f overrides.
- Switched template scanning to recursive rglob across .yaml/.yml/.tpl and stripped Go-template comments.
- Expanded DEPRECATED_APIS table with current Kubernetes removals.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified Real-Demand Evidence (2023–2026)

- https://github.com/helm/helm/issues/11775
- https://github.com/yannh/kubeconform/issues/299
- https://github.com/helm-unittest/helm-unittest/issues/363

## Verified References

- https://github.com/helm/helm
- https://github.com/yannh/kubeconform
- https://github.com/helm-unittest/helm-unittest
