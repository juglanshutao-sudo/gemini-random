# Proxmox VE 离线安全加固审计器 (CVE-2026-157312 / 137688 / 158251)

- **Batch / Slot**: `20270101-g46a` / `P09`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Entry Point**: `src/cli.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

面向 Proxmox VE 虚拟化宿主机 `pveversion -v` 导出文本与管理代理 Compose 的离线安全审计工具，覆盖 CVSS 9.9 CVE-2026-157312（spiceterm/vncterm 宿主机 root RCE）、CVE-2026-137688（pve-qemu-kvm < 11.1.3-5）、CVSS 9.1 CVE-2026-158251（libpve-network-perl < 1.1.2）、EOL VE 8 与 8006/3128 端口公网暴露。

## Core Mechanism & Verified V2 Results

V2 修正 SARIF 标识为 `proxmox-ve-auditor`（P0），实现完整 Debian 版本解析（支持 `epoch:` 与 `~` 预发布/backport 排序如 `3.4.3~bpo12+1 < 3.4.3` 且 `1:10.9.9-9 > 0:11.1.3-5`）（P1），放宽 `pveversion` 文件名发现并精确匹配 8006/3128 目标端口。

## Real-World Demand Evidence (Publicly Verifiable)

- https://www.elith.ai/knowledge/proxmox-ve-console-qemu-vulnerability-host-root-code-execution
- https://cybereye-tech.jp/vulnerabilities/cve-2026-158251

## Reference Projects & Gap Analysis

- https://github.com/proxmox/pve-manager
- https://github.com/cisofy/lynis
- https://github.com/aquasecurity/trivy

**Gap Analysis**: 相较 Lynis 宿主机在线扫描，本工具完全离线解析 `pveversion -v` 快照并集成 2026 关键 CVE 规则，尚未审计 `/etc/pve/firewall` 规则或 Ceph 集群加密配置。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R4 Security Auditor QA)
- **Review Summary**: R4 发现 tool.driver.name 硬编码、Debian epoch 与 ~bpo 排序缺失、pveversion-output.txt 文件名漏检及 80060 端口误报。V2 全部修复并通过 3/3 对抗单测与 SARIF 实测（insecure=7, hardened=0）。
- **Visual Verification**: `not_applicable_cli_tool`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
