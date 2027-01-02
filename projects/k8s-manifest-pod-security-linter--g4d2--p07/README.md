# Kubernetes Manifest Pod Security Standards (PSS) Linter CLI

- **Batch / Slot**: `20261230-g4d2` / `P07`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/k8s_sec_linter.py`
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Multi-document Kubernetes YAML Pod Security Standards linter checking privileged containers, root UID conflicts, host namespaces, dangerous Linux capabilities, and ephemeral containers.

## Core Mechanism

Audits `containers`, `initContainers`, and `ephemeralContainers` across Pod/Deployment/DaemonSet/Job templates with explicit `runAsUser: 0` override detection and capability allowlist checks.

## V2 Adversarial Review Fixes

- Flagged `runAsUser: 0` even when `runAsNonRoot: true` is simultaneously set (catching runtime-failing contradictory manifests).
- Extended container traversal to `ephemeralContainers`.
- Added `hostIPC: true` and disallowed `capabilities.add` (`SYS_ADMIN`, `NET_ADMIN`, `ALL`, etc.) checks.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://github.com/stackrox/kube-linter/issues/855
- https://github.com/aquasecurity/trivy/issues/8210
- https://github.com/kyverno/kyverno/issues/10075
