# Casdoor IAM 离线安全加固审计器 (CVE-2026-52352)

- **Batch / Slot**: `20270101-g46a` / `P06`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Entry Point**: `src/cli.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

面向 Casdoor 开源身份认证系统的离线配置审计工具，覆盖 CVE-2026-52352（< v3.128.0）、`app.conf` 中 `runmode=dev` 调试模式、弱 `verificationSalt` 与 MySQL/PostgreSQL 端口公网暴露，支持 SARIF 2.1.0 CI 集成。

## Core Mechanism & Verified V2 Results

V2 修正 SARIF 工具标识为 `casdoor-auditor`（P0），将 `app.conf` 切换至 `parse_ini_sections` 并支持 `;` 行尾注释剥离（P1），按 Casdoor 服务作用域独立合并配置防止旁路服务 `runmode=prod` 覆盖（P0），并采用精确目标端口解析避免 `33060` 误报。

## Real-World Demand Evidence (Publicly Verifiable)

- https://nvd.nist.gov/vuln/detail/CVE-2026-52352
- https://github.com/casdoor/casdoor/releases/tag/v3.128.0

## Reference Projects & Gap Analysis

- https://github.com/casdoor/casdoor
- https://github.com/aquasecurity/trivy
- https://github.com/Checkmarx/kics

**Gap Analysis**: 相较 KICS/Trivy，本工具专为 Casdoor `app.conf` + Compose 联动配置设计，尚未审计 OAuth 回调白名单或 LDAP TLS 证书校验配置。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R4 Security Auditor QA)
- **Review Summary**: R4 发现 tool.driver.name 硬编码、app.conf 分号注释绕过、跨服务 runmode 覆盖与 33060 端口误报。V2 全部修复并通过 3/3 对抗单测与 SARIF 实测（insecure=4, hardened=0）。
- **Visual Verification**: `not_applicable_cli_tool`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
