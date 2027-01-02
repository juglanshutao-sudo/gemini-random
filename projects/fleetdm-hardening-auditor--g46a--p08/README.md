# FleetDM 离线安全加固审计器 (CVE-2026-130762)

- **Batch / Slot**: `20270101-g46a` / `P08`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Entry Point**: `src/cli.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

面向 FleetDM（osquery 终端管理平台）的离线安全配置审计器，检测 CVE-2026-130762（< 4.92.0）、弱 `FLEET_AUTH_JWT_KEY`、`FLEET_SERVER_TLS` 关闭及 MySQL/Redis 后端端口公网暴露。

## Core Mechanism & Verified V2 Results

V2 修正 SARIF 标识为 `fleetdm-auditor`（P0），补全 `FLEET_SERVER_TLS=off` 识别并放宽服务识别支持 `fleet-server` 命名（P1），按服务作用域隔离环境变量（P0），并采用精确目标端口解析避免 `63790`/`33060` 误报。

## Real-World Demand Evidence (Publicly Verifiable)

- https://app.opencve.io/cve/?vendor=fleetdm

## Reference Projects & Gap Analysis

- https://github.com/fleetdm/fleet
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

**Gap Analysis**: 相较 Checkov/Trivy，本工具开箱覆盖 FleetDM 专属 JWT/TLS/CVE-2026-130762 规则，尚未解析 MDM APNs/SCEP 证书配置。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R4 Security Auditor QA)
- **Review Summary**: R4 发现 tool.driver.name 硬编码、FLEET_SERVER_TLS=off 绕过、fleet-server 漏检与 63790 端口误报。V2 全部修复并通过 3/3 对抗单测与 SARIF 实测（insecure=4, hardened=0）。
- **Visual Verification**: `not_applicable_cli_tool`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
