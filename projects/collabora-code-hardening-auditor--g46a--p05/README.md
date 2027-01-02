# Collabora Online CODE 离线安全加固审计器 (CVE-2026-110447 CISA KEV)

- **Batch / Slot**: `20270101-g46a` / `P05`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Entry Point**: `src/cli.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

面向自托管 Nextcloud/Collabora Online Built-in CODE Server 的零依赖离线配置审计工具，覆盖 CISA KEV CVE-2026-110447（< 26.4.303 OS 命令注入）、9980 WOPI 端口公网暴露、SSL 终止缺失、弱管理口令与特权容器检测，输出 Text/JSON/SARIF 2.1.0。

## Core Mechanism & Verified V2 Results

V2 采纳 R4 全部整改：修正 SARIF `tool.driver.name` 为 `collabora-code-auditor`（P0），改为按匹配服务独立评估环境变量以杜绝跨服务覆盖绕过（P0），先剥离列表项行尾 `#` 注释再切分键值（P0），修复长语法 IPv6 `host_ip: "::1"` 误报与 `codercom/code-server` 误匹配（P0），并改用 `parse_port_target` 精确匹配容器端口 9980（P1）。

## Real-World Demand Evidence (Publicly Verifiable)

- https://nvd.nist.gov/vuln/detail/cve-2026-110447

## Reference Projects & Gap Analysis

- https://github.com/CollaboraOnline/online
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

**Gap Analysis**: 相较 Trivy/Checkov 通用 IaC 扫描器，本工具零外部依赖、直接针对 Collabora WOPI/SSL/CVE-2026-110447 细粒度规则开箱即用，尚未解析 `env_file` 外部引用与 Kubernetes Helm values。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R4 Security Auditor QA)
- **Review Summary**: R4 发现 CLI/SARIF 工具名硬编码、全局 env_map 跨服务覆盖、引号环境变量行尾注释丢失、长语法 IPv6 ::1 误报、code-server 子串误报及端口子串误报。V2 全部修复并通过 3/3 对抗单测与 SARIF 实测（insecure=5, hardened=0）。
- **Visual Verification**: `not_applicable_cli_tool`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
