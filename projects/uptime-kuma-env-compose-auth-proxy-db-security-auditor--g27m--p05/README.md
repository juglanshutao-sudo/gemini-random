# Uptime Kuma Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g27m` / `P05`
- **Domain**: `C` | **Exploration R&D**: `False` | **Real-Demand Utility**: `True`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## 1. Overview & Core Mechanism
Offline static security auditor for Uptime Kuma Docker Compose and .env deployments with SARIF 2.1.0 output, grounded in CVE-2026-32230 and CVE-2026-136135.

**Core Mechanism**: Zero-dependency Compose/env parser with inline comment stripping, flow-list & env_file dict support, Compose-over-.env precedence, @sha256 digest & prerelease semver parsing, and container escape checks.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-c7hf-c5p5-5g6h
- https://github.com/advisories/GHSA-wh5c-29mc-r779
- https://github.com/louislam/uptime-kuma

**Gap Analysis**: Generic scanners like Trivy and Checkov flag generic Dockerfile/Compose misconfigurations but do not audit Uptime Kuma-specific proxy trust (`UPTIME_KUMA_TRUST_PROXY`), clickjacking (`UPTIME_KUMA_DISABLE_FRAME_SAMEORIGIN`), external DB password entropy, or CVE-2026-32230 (<2.2.0) version thresholds offline.

## 3. Key Verification Results & Findings
真实需求证据：`CVE-2026-32230` (`GHSA-c7hf-c5p5-5g6h`, fixed `2.2.0`)、`CVE-2026-136135` (`GHSA-wh5c-29mc-r779`)。支持 `UKUMA-001..005` 及 `ESC1..ESC7` 全套离线规则与 SARIF 2.1.0 输出。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
