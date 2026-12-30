# Rust Cargo.toml / Cargo.lock 供应链安全检查器 (`cargo-toml-lock-sec-lint--gem16c1--p10`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P10` · **类别**：`D（科学计算与物理仿真）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`cargo_sec_lint.py`

## 简介

基于 Python 标准库 tomllib 的 Rust Cargo.toml 与 Cargo.lock 离线供应链审计器，覆盖通配版本、未锁定 git、明文源、缺失校验和、build.rs/proc-macro 与 patch 覆盖。

## 真实需求证据

Rust 项目供应链安全实践中，未锁定 commit rev 的 git 依赖、通配版本、明文 http/git 源、缺失 Cargo.lock 校验和及未审计 build.rs/proc-macro 是核心风险面（参考 RustSec 与 Cargo 安全指南）。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #2 指出漏扫 workspace.dependencies 与 target.<cfg>.dependencies、CRG-002 对可变 tag 未区分等级、漏报 git+git:// / sparse+http:// 与 proc-macro（MAJOR）。
- **V3 修复与复验**：递归扫描 workspace 与 target 依赖表，区分 tag（MEDIUM）与无锁定（HIGH），补齐 git+git://、sparse+http://、0.* 通配与 proc-macro 检测，2/2 自测通过。

## 权威参照

- [The Cargo Book — Specifying Dependencies & Cargo.lock](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html)
- [RustSec Advisory Database & cargo-audit](https://rustsec.org/)
- [OpenSSF Scorecard — Pinned Dependencies](https://github.com/ossf/scorecard/blob/main/docs/checks.md#pinned-dependencies)
