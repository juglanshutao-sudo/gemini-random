# Listmonk Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g27m` / `P09`
- **Domain**: `C` | **Exploration R&D**: `False` | **Real-Demand Utility**: `True`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## 1. Overview & Core Mechanism
Offline static security auditor for Listmonk Docker Compose and .env deployments with SARIF 2.1.0 output, grounded in CVE-2026-34828 and CVE-2026-21483.

**Core Mechanism**: Audits Listmonk >=6.0.1 pinning, admin & PostgreSQL credentials, DB SSL mode, public archive XSS exposure, SMTP TLS verification, session cookie Secure/SameSite flags, port 9000 exposure, and container escapes.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-h5j9-cvrw-v5qh
- https://www.miggo.io/vulnerability-database/cve/CVE-2026-21483
- https://github.com/knqyf263/trivy#vulnerability-detection

**Gap Analysis**: Standard static scanners do not inspect Listmonk's double-underscore env schema (`LISTMONK_db__ssl_mode`, `LISTMONK_smtp__tls_type`, `LISTMONK_app__cookie_secure`) or campaign archive XSS exposure (CVE-2026-21483); this tool provides targeted offline CI checks.

## 3. Key Verification Results & Findings
真实需求证据：`CVE-2026-34828` (`GHSA-h5j9-cvrw-v5qh`)、`CVE-2026-21483` (`GHSA-jmr4-p576-v565`)。支持 `LMONK-001..008` 及 `ESC1..ESC7` 与 SARIF 输出。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
