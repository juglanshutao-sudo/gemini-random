# Batch 4 (`20261230-g4d2`) Delivery & Verification Report

- **Branch**: `batch/20261230-g4d2` -> merged `--no-ff` into `main`
- **Status**: `completed_local_pending_remote_push` (16/16 projects at `V3`, 16/16 automated test suites PASS)
- **Composition**: 4 Exploration R&D (`P01`–`P04`, 3 independent reviewers each) + 5 Real-Demand CLIs (`P05`–`P09`, grounded in 2023–2026 public GitHub issues) + 7 Interactive / AI / Systems (`P10`–`P16`)

## Project Matrix

| Slot | Project | Cat | Track | Reviews | Visual Check | Tests |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P01 | `mcmc-hmc-vs-rwmh-funnel-lab--g4d2--p01` | E | Exploration | 3 独立评审 (R&D Fairness + Math/Code + Stats) | verified_via_view_file | PASS |
| P02 | `b-tree-vs-skiplist-vs-art-bench--g4d2--p02` | G | Exploration | 3 独立评审 (R&D Fairness + Math/Code + Stats) | verified_via_view_file | PASS |
| P03 | `lz77-vs-bwt-mtf-huffman-lab--g4d2--p03` | G | Exploration | 3 独立评审 (R&D Fairness + Math/Code + Stats) | verified_via_view_file | PASS |
| P04 | `adamw-vs-muon-vs-lbfgs-illcond-lab--g4d2--p04` | E | Exploration | 3 独立评审 (R&D Fairness + Math/Code + Stats) | verified_via_view_file | PASS |
| P05 | `openapi-spec-breaking-auditor--g4d2--p05` | C | Real-Demand | 1 独立评审 (Real-Demand CLI) | not_applicable_cli | PASS |
| P06 | `pyproject-lock-drift-auditor--g4d2--p06` | C | Real-Demand | 1 独立评审 (Real-Demand CLI) | not_applicable_cli | PASS |
| P07 | `k8s-manifest-pod-security-linter--g4d2--p07` | C | Real-Demand | 1 独立评审 (Real-Demand CLI) | not_applicable_cli | PASS |
| P08 | `terraform-hcl-iam-blast-linter--g4d2--p08` | C | Real-Demand | 1 独立评审 (Real-Demand CLI) | not_applicable_cli | PASS |
| P09 | `systemd-unit-hardening-auditor--g4d2--p09` | C | Real-Demand | 1 独立评审 (Real-Demand CLI) | not_applicable_cli | PASS |
| P10 | `astar-jps-dstar-pathfinding-arena--g4d2--p10` | A | Core | 1 独立评审 (Interactive/AI/Systems) | blocked_by_sandbox_chromium_zygote | PASS |
| P11 | `wave-function-collapse-tile-studio--g4d2--p11` | A | Core | 1 独立评审 (Interactive/AI/Systems) | blocked_by_sandbox_chromium_zygote | PASS |
| P12 | `l-system-botanical-fractal-loom--g4d2--p12` | B | Core | 1 独立评审 (Interactive/AI/Systems) | blocked_by_sandbox_chromium_zygote | PASS |
| P13 | `bezier-easing-spring-motion-lab--g4d2--p13` | D | Core | 1 独立评审 (Interactive/AI/Systems) | blocked_by_sandbox_chromium_zygote | PASS |
| P14 | `bm25-rerank-calib-eval-lab--g4d2--p14` | E | Core | 1 独立评审 (Interactive/AI/Systems) | not_applicable_cli | PASS |
| P15 | `chord-dht-consistent-hash-sim--g4d2--p15` | G | Core | 1 独立评审 (Interactive/AI/Systems) | not_applicable_cli | PASS |
| P16 | `mvcc-ssi-transaction-anomaly-sim--g4d2--p16` | G | Core | 1 独立评审 (Interactive/AI/Systems) | not_applicable_cli | PASS |

## Exploration R&D Highlights (V2 Verified)

1. **P01 (MCMC Geometry)**: Non-centered reparameterization of 10D Neal's Funnel reduces `HMC(DualAvg)` divergences from `3.25%` to `0.00%`, improves max-dim split R-hat from `1.0538` to `1.0003`, and boosts min-dim ESS/1k post-warmup evals 16.6× (`5.12 ± 3.52` -> `85.23 ± 17.21`).
2. **P02 (Ordered Indexes)**: Across 50% hit / 50% miss workloads (`N=5,000`, 5-repeat medians), `ART` wins point lookups (`0.795–2.146 µs`, `<=8` comparisons), while `B+Tree(32)` and `SkipList` dominate 50-key range scans (`4.94–6.60 µs` vs ART's `19.64–42.29 µs`).
3. **P03 (Lossless Compression)**: On exact 3,200 B corpora, adding RLE0 makes `BWT+MTF+RLE0+Huff` the best compressor on prose (`1.202 bpb`), JSON logs (`1.137 bpb`), and DNA motifs (`1.538 bpb`, below `H0=1.999 bpb`); `LZ77+Huff` leads prose throughput (`5,273.1 KiB/s`); stored-block fallback caps random noise at `8.002 bpb`.
4. **P04 (Ill-Conditioned Optimization)**: With normalized `||M||_F=1` and matched cosine LR decay, `Muon(NS-5,cos)` reaches `7.252e-10` relative loss at `cond=200` (surpassing `AdamW`'s `4.810e-05` and `L-BFGS`'s `1.279e-06` at 250 evals), while `L-BFGS` reaches `1e-4` in the fewest oracle calls (`29.0` evals).

## Honest Environment Limitations

- **GitHub Remote Push**: No `gh` CLI, SSH keys, or `GITHUB_TOKEN` exist in this sandbox. All commits, branches (`main`, `lab/coordination`, `batch/20261230-g4d2`), and catalog artifacts are verified locally and exported as a `.tar.gz` bundle.
- **Headless Chromium**: Container zygote/seccomp blocks headless Chromium, so interactive HTML projects (`P10`–`P13`) are verified via Node.js engine/logic unit tests and marked `blocked_by_sandbox_chromium_zygote`. All 4 matplotlib PNG charts (`P01`–`P04`) were visually inspected via `view_file`.
