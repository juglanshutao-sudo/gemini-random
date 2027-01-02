# Linkwarden Offline Compose/.env Security & CVE-2026-134839 Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g30t` / `P05`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/cli.py`

## Overview

Offline static security auditor for Linkwarden Docker Compose and .env deployments detecting CVE-2026-134839 (< 2.17.0 archive authorization bypass), weak NEXTAUTH_SECRET, public port exposure, and root container execution with SARIF 2.1.0 output.

## Core Mechanism

Zero-dependency Python YAML/Compose + .env parser with Compose-over-.env precedence, semver/digest/registry-port tag parsing, exact loopback port validation, entropy checks, SARIF 2.1.0 rules metadata, and CI `--fail-on` exit codes.

## Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-475h-82h8-768x
- https://github.com/linkwarden/linkwarden
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Live scanners like Nuclei require running instances and miss pre-deploy Compose/.env misconfigurations (weak NEXTAUTH_SECRET, Compose env overrides, public port bindings). This offline auditor catches CVE-2026-134839 and deployment hardening flaws directly in CI.

## Key Verified Results

- Verifies **CVE-2026-134839** (`GHSA-475h-82h8-768x`, Linkwarden `< 2.17.0`), `NEXTAUTH_SECRET` strength, database credential hygiene, `user: root`, and port exposure (`NET-001`).
- **4/4 unit & red-team bypass tests passing** including SARIF 2.1.0 schema and `--fail-on` CI exit codes.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P05` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent security red-team reviewer (R4)) followed by targeted fixes: Closed all R4 red-team bypasses: `@sha256:` tag+digest & registry-port & pre-release semver parsing, bare/IPv6/non-exact-loopback/`network_mode: host` port checks, `user: root` audit, corrected Compose-over-.env precedence, low-entropy repetition check, SARIF `tool.driver.rules` + `security-severity`, and non-zero exit on missing input paths.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
