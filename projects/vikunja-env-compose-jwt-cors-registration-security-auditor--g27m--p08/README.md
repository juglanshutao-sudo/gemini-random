# Vikunja Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g27m` / `P08`
- **Domain**: `C` | **Exploration R&D**: `False` | **Real-Demand Utility**: `True`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## 1. Overview & Core Mechanism
Offline static security auditor for Vikunja self-hosted deployments with SARIF 2.1.0 output, grounded in CVE-2026-111922 (GHSA-r87c-f263-6pfc) and CVE-2026-111920.

**Core Mechanism**: Enforces Vikunja >=2.7.0 image pinning, JWT secret or JWTSECRETFILE validation, strict CORS origin hygiene (blocking *, localhost, 127.0.0.1, null), registration/HTTPS checks, port 3456 binding, and container escape checks.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/advisories/ghsa-r87c-f263-6pfc
- https://www.sentinelone.com/vulnerability-database/cve-2026-111920/
- https://github.com/knqyf263/trivy#vulnerability-detection

**Gap Analysis**: Generic Compose linters lack awareness of Vikunja's `VIKUNJA_SERVICE_JWTSECRETFILE` secret-file pattern and CVE-2026-111922 CORS origin hardening (`127.0.0.1`/`null`/`localhost`); this offline auditor eliminates false positives while catching real JWT/CORS regressions.

## 3. Key Verification Results & Findings
真实需求证据：`CVE-2026-111922` (`GHSA-r87c-f263-6pfc`, fixed `2.7.0`)、`CVE-2026-111920`。支持 `VIKU-001..006` 及 `ESC1..ESC7` 与 SARIF 输出。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
