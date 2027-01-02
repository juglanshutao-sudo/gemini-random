# Wallabag Offline Security Auditor (CVE-2026-156965, Symfony Secret, SSRF & Registration)

- **Batch / Slot**: `20261231-g29r` / `P09`
- **Category**: `C` (Real-Demand Utility)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## Overview

Offline security auditor for Wallabag self-hosted read-it-later deployments targeting CVE-2026-156965 (GHSA-5fwr-8p57-74qh, fixed in 2.6.18 / 2.7.0-alpha.2), default ovmpm63 secret, open registration SSRF exposure, and HTTP exposure.

## Core Mechanism

Semver prerelease comparator (2.7.0-alpha.1 vs 2.7.0-alpha.2), default Symfony secret detection, unset/falsy FOSUSER_CONFIRMATION auditing, per-service port scoping, and SARIF 2.1.0.

## Key V2 Adversarial Review Remediations

Fixed WBAG-005 to flag unset FOSUSER_CONFIRMATION when registration is open, verified 2.7.0-alpha.1 vs 2.7.0-alpha.2 prerelease boundary, and upgraded shared parser.

## Verified Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-5fwr-8p57-74qh
- https://github.com/wallabag/wallabag
- https://dokploy.com/templates/wallabag

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
