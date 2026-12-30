# Stirling-PDF Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g28q` / `P09`
- **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/auditor.py`

## Overview
Offline static security auditor for Stirling-PDF Docker Compose and .env deployments with SARIF 2.1.0 output, grounded in CVE-2026-119342 (GHSA-pr4g-9qp2-g8j8, fixed 2.13.2).

## Core Mechanism
Variant-aware tag parser (-fat / -ultra-lite / s-pdf legacy image), strict auth bypass detection (catching DOCKER_ENABLE_SECURITY=true + SECURITY_ENABLELOGIN=false), CSRF & URL-to-PDF SSRF checks, and SARIF 2.1.0.

## Key Empirical / Functional Findings
Catches `frooodle/s-pdf:latest-fat`, `< 2.13.2`, explicit `SECURITY_ENABLELOGIN=false` bypass, `SECURITY_CSRFDISABLED=true`, and `SYSTEM_ENABLEURLTOPDF=true`, while passing hardened `2.13.2-fat` cleanly.

## Reference Projects & Gap Analysis
- https://nvd.nist.gov/vuln/detail/CVE-2026-119342
- https://github.com/Stirling-Tools/stirling-pdf
- https://github.com/Stirling-Tools/Stirling-PDF-chart

**Gap Analysis**: Stirling-PDF uses multi-flavor tags (`:latest-fat`, `:2.13.2-ultra-lite`), legacy `frooodle/s-pdf` names, and interacting security env toggles that generic scanners miss; this tool audits all of them offline.

## Verification & Independent Review
- **Reviewers**: 1 independent security red-team reviewer (R4)
- **Visual Verification**: `not_applicable_cli`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
