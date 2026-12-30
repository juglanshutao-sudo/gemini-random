# Flowise Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g27m` / `P07`
- **Domain**: `C` | **Exploration R&D**: `False` | **Real-Demand Utility**: `True`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## 1. Overview & Core Mechanism
Offline static security auditor for Flowise Docker Compose and .env deployments with SARIF 2.1.0 output, grounded in GHSA-9gvv-qjj3-2p6g, GHSA-vmv7-4m6c-3cg5, and CVE-2026-151542.

**Core Mechanism**: Audits Flowise image pinning (>=3.1.5), dashboard credentials, secret-key overwrite entropy, dangerous NodeVM external/builtin dependency allowlists, CORS wildcards, port 3000 exposure, and container escapes.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/FlowiseAI/Flowise/security/advisories
- https://www.cve.org/CVERecord?id=CVE-2026-151542
- https://github.com/knqyf263/trivy#vulnerability-detection

**Gap Analysis**: Standard container linters do not understand Flowise's NodeVM sandbox escape vectors (`TOOL_FUNCTION_EXTERNAL_DEP` / `TOOL_FUNCTION_BUILTIN_DEP` exposing `fs`/`os`/`vm`/`child_process`/`puppeteer`/`playwright`) or credential encryption overwrite keys; this tool catches them offline in CI.

## 3. Key Verification Results & Findings
真实需求证据：`GHSA-9gvv-qjj3-2p6g`、`GHSA-vmv7-4m6c-3cg5`、`CVE-2026-151542` (<=3.1.4)。支持 `FLOW-001..006` 及 `ESC1..ESC7` 与 SARIF 输出。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
