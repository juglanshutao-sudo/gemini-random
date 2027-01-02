# Cargo.toml & Cargo.lock Supply-Chain Security Auditor CLI

- **批次 / 槽位**: `20261230-g9k4` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/cargo_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Rust Cargo.toml and Cargo.lock supply-chain auditor catching unpinned git/wildcard dependencies, target-specific tables, renamed package= crates, insecure git:// / git+http:// URLs, and invalid lockfile checksums.

## 核心机制

Full TOML traversal including [target.*.dependencies], renamed package= resolution, 40/64-hex rev & 64-hex SHA-256 checksum validation, and plaintext git:// / git+http:// protocol rejection.

## V2–V3 实测结果与验收结论

All V2 Cargo supply-chain audit tests pass including [target.*.dependencies], renamed crates, rev/checksum hex validation, and insecure git URL detection.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER blind spot by scanning [target.*.dependencies] and resolving renamed package= crate specifications.
- Added git:// and Cargo.lock git+http:// detection plus strict 40/64-hex rev and 64-hex checksum validation.

## 真实需求证据

- https://github.com/rustsec/rustsec/issues/1779
- https://github.com/EmbarkStudios/cargo-deny/issues/931
- https://github.com/EmbarkStudios/cargo-deny/issues/829
- https://github.com/rust-lang/cargo/issues/15960

## 参考项目与文献

- https://github.com/embarkstudios/cargo-deny
- https://github.com/mozilla/cargo-vet
- https://github.com/Pnwcomputers/ULTIMATE-CYBERSECURITY-MASTER-GUIDE/blob/main/Rust/cargo-crates-and-supply-chain.md
