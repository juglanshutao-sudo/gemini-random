# Bytebase DBHub MCP Offline Security Auditor (CVE-2026-79536 / GHSA-g895-64w3-7fgh)

- **Batch / Slot**: `20261231-g32v` / `P09`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Offline static security auditor for Bytebase DBHub MCP server Compose, .env, and dbhub.toml deployments targeting CVE-2026-79536 (<=1.2.0 SQL injection) plus --readonly enforcement, privileged DSN credentials, TLS sslmode, and HTTP/SSE API key protection.

## Core Mechanism
Python stdlib tomllib parser for dbhub.toml combined with line-preserving Compose inspection detecting <=1.2.0 images, explicit --readonly=false / READONLY=false, missing or weak sslmode in PostgreSQL/MySQL DSNs, SSE transport exposure, and SARIF 2.1.0 gating.

## Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-g895-64w3-7fgh
- https://github.com/bytebase/dbhub
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: MCP database gateways like DBHub introduce high-blast-radius SQLi risks when paired with privileged DB credentials or writable modes; generic Compose linters do not parse dbhub.toml or DSN query parameters. This auditor links CVE-2026-79536 with DSN least-privilege and TLS checks.

## V2 Remediation Highlights
Replaced regex TOML parsing with stdlib tomllib (eliminating comment FPs), detected --readonly=false bypass, added SSE transport and missing sslmode checks, exact SARIF line numbers, and low-entropy API key rejection.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
