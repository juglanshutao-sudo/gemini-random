# Dokploy Offline Security Auditor (CVE-2026-82954 Path Traversal, Traefik, Docker & Auth)

- **Batch / Slot**: `20261231-g29r` / `P08`
- **Category**: `C` (Real-Demand Utility)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## Overview

Offline security auditor for Dokploy PaaS deployments targeting CVE-2026-82954 (GHSA-mqx4-45wh-4j76 writeTraefikConfigInPath traversal <= 0.29.7), auth secrets, DATABASE_URL credentials/TLS, Traefik CLI flags, and docker.sock mounts.

## Core Mechanism

URL-parsed DATABASE_URL password strength & TLS check, Compose command-line inspection for --api.insecure=true / --api.dashboard=true, long-syntax volume docker.sock detection, and SARIF 2.1.0.

## Key V2 Adversarial Review Remediations

Upgraded DOKP-003 to parse DATABASE_URL passwords via urlparse + is_weak_secret, added Traefik CLI flag detection in DOKP-004, and fixed long-syntax docker.sock bypass.

## Verified Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-mqx4-45wh-4j76
- https://github.com/dokploy/dokploy
- https://dokploy.com/templates/wallabag

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
