# Teleport 离线安全加固审计器 (CVE-2026-150024 & CVE-2026-150025)

- **Batch / Slot**: `20270101-g46a` / `P07`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Entry Point**: `src/cli.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

面向 Gravitational Teleport 部署的离线安全审计器，检测 CVE-2026-150024（17.5.0–19.0.2 硬件密钥代理 `$TMPDIR` 劫持）、CVE-2026-150025（Proxy 桌面 DoS）、共享 `/tmp` 环境变量与 Auth 3025 端口公网暴露。

## Core Mechanism & Verified V2 Results

V2 修正 SARIF 标识为 `teleport-auditor`（P0），采用 `posixpath.normpath` 规范化 `TMPDIR` 阻断 `/tmp/` 与 `/tmp/teleport/` 子目录绕过（P1），按服务作用域隔离环境变量杜绝 sidecar 覆盖绕过（P0），精确匹配容器端口 3025 并正确拦截预发布版本 `19.0.3-rc1`。

## Real-World Demand Evidence (Publicly Verifiable)

- https://www.cve.org/CVERecord?id=CVE-2026-150024
- https://devin.ai/security/threats/gthreat-693b9b4b8add4bdeb7671d3d4e6d01e9

## Reference Projects & Gap Analysis

- https://github.com/gravitational/teleport
- https://github.com/aquasecurity/trivy
- https://github.com/anchore/grype

**Gap Analysis**: 相较 Grype/Trivy，本工具结合了 Teleport 版本窗口与 `TMPDIR` 运行时目录及 Auth 3025 网络面静态审计，尚未解析 `teleport.yaml` 内部 RBAC 与会话录制策略。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R4 Security Auditor QA)
- **Review Summary**: R4 发现跨服务 TMPDIR 覆盖绕过、/tmp/ 尾斜杠与子目录绕过、tool.driver.name 硬编码与 30250 端口误报。V2 全部修复并通过 3/3 对抗单测与 SARIF 实测（insecure=4, hardened=0）。
- **Visual Verification**: `not_applicable_cli_tool`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
