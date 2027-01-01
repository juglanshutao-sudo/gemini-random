# Gitea Org-Mode & app.ini Hardening Auditor (CVE-2026-59774)

- **Batch / Slot**: `20270101-g49a` / `P06`
- **Category**: `E` | **Exploration**: `False` | **Real Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency offline security auditor for Gitea `app.ini` configurations detecting CVE-2026-59774 (CVSS 9.8, Org-mode `#+INCLUDE` arbitrary file read in Gitea 1.22.1..1.27.0), weak/whitespace `INTERNAL_TOKEN`/`SECRET_KEY`, open registration, and insecure HTTP listeners, emitting JSON and SARIF 2.1.0.

## Public Real-Demand Evidence (2026 CVE)
- https://aviatrix.ai/threat-research-center/critical-gitea-flaw-cve-2026-59774/

## Reference Projects & Gap Analysis
- [Gitea Doctor](https://docs.gitea.com/administration/command-line#doctor) — **Gap**: Requires a live Gitea binary and database rather than offline `app.ini` CVE-2026-59774 posture auditing with SARIF 2.1.0 CI integration.
- [Lynis](https://github.com/CISOfy/lynis) — **Gap**: General Linux host hardening tool without Gitea `app.ini` section-aware rules or CVE-2026-59774 Org-mode exposure detection.
- [Semgrep](https://github.com/semgrep/semgrep) — **Gap**: Code SAST engine that does not natively evaluate Gitea INI section semantics, prerelease version boundaries, and token entropy offline.

## V2 Verified Highlights & Remediation
- Detects CVE-2026-59774 (CVSS 9.8, Aug 5 2026) vulnerable Gitea 1.22.1..1.27.0 (including 1.27.1-rc1 prereleases) with public repo/Org-mode exposure.
- R4 V2 hardening: quote-aware inline `#`/`;` INI comment stripping, last-write-wins per-section key overrides, whitespace-only token rejection, and prerelease version checks.
- Emits JSON and SARIF 2.1.0 with exit code 2 on findings and 0 on hardened configs.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/auditor.py samples/insecure_app.ini --format sarif
```

## Review & Verification
- **Adversarial Review**: R4 (Security Auditors QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
