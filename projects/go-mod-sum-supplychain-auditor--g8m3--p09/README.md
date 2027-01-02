# Go go.mod & go.sum Supply-Chain Security Auditor CLI

- **批次 / 槽位**: `20261230-g8m3` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/gomod_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Go module supply-chain auditor inspecting go.mod/go.sum for replace RHS typosquats, pseudo-versions, missing checksums, retracted versions, and local/Windows path leaks.

## 核心机制

Full replace RHS auditing (typosquats, pseudo-versions, go.sum coverage), gopkg.in/*.vN exemption for GOM008, retract and spaceless require( parsing, and Windows path detection.

## V2–V3 实测结果与验收结论

All V2 Go supply-chain audit tests pass including replace RHS checks, gopkg.in exemption, retract parsing, and Windows path detection.

## V2 独立对抗评审整改摘要

- Audited replace RHS targets for typosquats, pseudo-versions, and missing go.sum checksums.
- Exempted gopkg.in/*.vN from GOM008, parsed retract and spaceless require( blocks, and detected Windows local paths.

## 真实需求证据

- https://github.com/golang/go/issues/79070
- https://github.com/golang/go/issues/81834
- https://github.com/golang/go/issues/76485
- https://github.com/golang/go/issues/68669
- https://github.com/google/osv-scanner/issues/1443

## 参考项目与文献

- https://github.com/unidoc/unisupply
- https://github.com/golang/vuln
- https://github.com/google/osv-scanner
- https://github.com/jlevy/supply-chain-hardening/blob/main/guidelines/hardening-go.md
