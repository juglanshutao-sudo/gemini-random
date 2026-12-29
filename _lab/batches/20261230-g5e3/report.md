# Batch 5 (`20261230-g5e3`) Execution & Acceptance Report

- **Target Repository**: `juglanshutao-sudo/gemini-random` (strictly isolated from `codex-random`)
- **Batch Branch**: `batch/20261230-g5e3` -> merged `--no-ff` into `main`
- **Quota Verification**: 16 brand-new projects (`P01`–`P16`), **4** Exploration R&D (`P01`–`P04`, 3 independent reviewers each), **5** Real-Demand CLIs (`P05`–`P09`, verified 2023–2026 GitHub issues), **7** Interactive/Creative/AI/Systems (`P10`–`P16`, 1 independent reviewer each).
- **Cumulative Indexed Projects**: **80** (`exploration=20`, `demand=25`) across Batches 1–5.
- **Automated Tests**: **16/16 PASS** (12 Python `unittest` + 4 Node.js).

## Project Ledger (`P01`–`P16`)

| Slot | Slug | Cat | Type | Stage | Tests | Reviewers | Visual Verification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P01 | `sketch-cms-vs-hll-vs-tdigest-stream-lab--g5e3--p01` | G | 探索研发 | V3 | PASS | 3 独立评审 (R&D Fairness + Math/Code + Stats) | `verified_via_view_file` |
| P02 | `conformal-vs-bootstrap-vs-quantile-uq-lab--g5e3--p02` | E | 探索研发 | V3 | PASS | 3 独立评审 (R&D Fairness + Math/Code + Stats) | `verified_via_view_file` |
| P03 | `cache-lru-vs-lfu-vs-s3fifo-vs-tinylfu-bench--g5e3--p03` | G | 探索研发 | V3 | PASS | 3 独立评审 (R&D Fairness + Math/Code + Stats) | `verified_via_view_file` |
| P04 | `fft-vs-stft-vs-wavelet-chirp-lab--g5e3--p04` | F | 探索研发 | V3 | PASS | 3 独立评审 (R&D Fairness + Math/Code + Stats) | `verified_via_view_file` |
| P05 | `graphql-schema-breaking-auditor--g5e3--p05` | C | 真实需求 | V3 | PASS | 1 独立评审 (Real-Demand CLI) | `not_applicable_cli` |
| P06 | `helm-values-template-lint-cli--g5e3--p06` | C | 真实需求 | V3 | PASS | 1 独立评审 (Real-Demand CLI) | `not_applicable_cli` |
| P07 | `csp-security-headers-auditor--g5e3--p07` | C | 真实需求 | V3 | PASS | 1 独立评审 (Real-Demand CLI) | `not_applicable_cli` |
| P08 | `protobuf-wire-compat-auditor--g5e3--p08` | C | 真实需求 | V3 | PASS | 1 独立评审 (Real-Demand CLI) | `not_applicable_cli` |
| P09 | `compose-prod-readiness-auditor--g5e3--p09` | C | 真实需求 | V3 | PASS | 1 独立评审 (Real-Demand CLI) | `not_applicable_cli` |
| P10 | `verlet-cloth-rope-tear-sandbox--g5e3--p10` | A | 作品 | V3 | PASS | 1 独立评审 (Interactive/AI/Systems) | `blocked_by_sandbox_chromium_zygote` |
| P11 | `cellular-sand-fluid-alchemy-lab--g5e3--p11` | A | 作品 | V3 | PASS | 1 独立评审 (Interactive/AI/Systems) | `blocked_by_sandbox_chromium_zygote` |
| P12 | `shader-sdf-raymarch-studio--g5e3--p12` | B | 作品 | V3 | PASS | 1 独立评审 (Interactive/AI/Systems) | `blocked_by_sandbox_chromium_zygote` |
| P13 | `regular-expression-nfa-dfa-visualizer--g5e3--p13` | D | 作品 | V3 | PASS | 1 独立评审 (Interactive/AI/Systems) | `blocked_by_sandbox_chromium_zygote` |
| P14 | `speculative-decoding-acceptance-sim--g5e3--p14` | E | 作品 | V3 | PASS | 1 独立评审 (Interactive/AI/Systems) | `not_applicable_cli` |
| P15 | `crdt-lww-rga-sync-lab--g5e3--p15` | G | 作品 | V3 | PASS | 1 独立评审 (Interactive/AI/Systems) | `not_applicable_cli` |
| P16 | `wasm-stack-vm-interpreter--g5e3--p16` | G | 作品 | V3 | PASS | 1 独立评审 (Interactive/AI/Systems) | `not_applicable_cli` |

## Key Exploration Conclusions (`P01`–`P04`)

1. **P01 (Streaming Sketches, 5 seeds, Zipf 1.15, N=25,000)**: At 2 KB, `CMS-CU` achieves `0.00897 ± 0.00153` top-32 error vs `CMS` `0.52202 ± 0.02394` and `SpaceSaving` `1.20214 ± 0.09580`; at 16 KB, `CMS-CU` reaches `0.0 ± 0.0` vs `SpaceSaving` `0.00311 ± 0.00121` and `CMS` `0.02951 ± 0.00284`. `HLL (p=12, 4 KB)` hits `0.69% ± 0.50%`. On Pareto `p99.9` at 16 KB (staging buffer strictly budgeted inside 16 KB), `t-Digest` achieves `1.79% ± 0.73%` vs `Reservoir` `25.48% ± 17.27%`.
2. **P02 (Distribution-Free UQ, 10 seeds, target 90%)**: Under heteroscedastic noise, `CQR` raises worst-slice coverage to `86.45% ± 2.24%` (width `3.11`) vs `SplitConformal` `80.15% ± 3.00%` (width `3.41`) and 60-resample `ResidualBootstrap` `74.30% ± 3.04%` (width `3.10`). Under in-support `Beta(3, 1.2)` covariate shift, `WeightedConformal` restores marginal coverage to `91.46% ± 1.75%`.
3. **P03 (Cache Eviction, 20% cache, 5 seeds steady-state)**: `zipf_web` (`Belady-OPT` `72.45%`): `W-TinyLFU` `53.50% ± 0.39%` ≈ `LFU-DA` `53.42%` ≈ `S3-FIFO` `53.23%` > `LRU` `49.38%`. `scan_heavy`: `S3-FIFO` `41.52% ± 1.12%` > `W-TinyLFU` `40.20%` > `LFU-DA` `39.33%` > `LRU` `34.02%`. `shifting_ws`: `S3-FIFO` `51.15% ± 0.38%` > `LFU-DA` `49.65%` > `LRU` `49.06%` > `W-TinyLFU` `48.40%`.
4. **P04 (Time-Frequency Resolution, shared `[0.15, 1.85]s` window, 15 off-grid bursts)**: `STFT(N=256)` minimizes chirp RMSE (`1.20 ± 0.02 Hz`, `0.325 ms`) with coarse burst timing (`8.11 ± 7.58 ms`); `STFT(N=64)` balances `4.63 ± 0.02 Hz` / `2.61 ± 1.54 ms` (`0.113 ms`); `Morlet-CWT` achieves the best joint accuracy (`1.84 ± 0.11 Hz`, `1.24 ± 0.88 ms`) at `16.043 ms`; `Windowed-FFT` runs in `0.049 ms` (`63.22 ± 1.37 Hz`, burst `N/A`).

## Honest Environment Limitations

1. **No GitHub Remote Credentials**: Sandbox lacks `gh`, `~/.ssh`, and `GITHUB_TOKEN`; all commits, branches (`main`, `lab/coordination`, `batch/20261230-g5e3`), and catalog updates are preserved in the exported `.tar.gz` archive with one-click push commands.
2. **Headless Chromium Blocked**: Container zygote/seccomp prevents headless Chromium screenshots for HTML UIs (`P10`–`P13`, marked `blocked_by_sandbox_chromium_zygote`). All 4 scientific PNG charts (`P01`–`P04`) were visually inspected directly via `view_file`.
