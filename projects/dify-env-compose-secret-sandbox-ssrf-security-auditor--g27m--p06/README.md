# Dify Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g27m` / `P06`
- **Domain**: `C` | **Exploration R&D**: `False` | **Real-Demand Utility**: `True`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## 1. Overview & Core Mechanism
Offline static security auditor for Dify self-hosted Docker Compose and .env stacks with SARIF 2.1.0 output, grounded in CVE-2026-42138 and 2026 Dify GHSAs.

**Core Mechanism**: Targeted dify-api/dify-web image version enforcement (>=1.13.1), SECRET_KEY & CODE_EXECUTION_API_KEY entropy checks, SSRF proxy egress validation, multi-header CORS wildcard checks, and container escape detection.

## 2. Verified Reference Projects & Gap Analysis
- https://nvd.nist.gov/vuln/detail/CVE-2026-42138
- https://github.com/langgenius/dify/security/advisories
- https://github.com/knqyf263/trivy#vulnerability-detection

**Gap Analysis**: General IaC scanners miss Dify-specific code-sandbox API key defaults (`CODE_EXECUTION_API_KEY`), SSRF proxy omission (`SSRF_PROXY_HTTP_URL`), and false-positive version checks on `dify-sandbox:0.2.x` sidecars; this auditor targets Dify's exact production hardening checklist offline.

## 3. Key Verification Results & Findings
真实需求证据：`CVE-2026-42138` (`GHSA-cg94-8v83-7hjj`, fixed `1.13.1`)、`GHSA-6j8g-rp8v-55vr`、`GHSA-phpv-94hg-fv9g`。支持 `DIFY-001..006` 及 `ESC1..ESC7` 与 SARIF 输出。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
