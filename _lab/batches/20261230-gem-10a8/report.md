# Gemini Random Lab — Batch 10 (`20261230-gem-10a8`) Acceptance Report

- **Batch ID**: `20261230-gem-10a8` (Branch: `batch/20261230-gem-10a8` -> merged into `main`)
- **Completion**: `16/16` brand-new zero-overlap projects (cumulative total: **160/160** across 10 batches)
- **Quotas**: 4 Exploratory R&D (`P11`, `P12`, `P13`, `P15`) | 5 Real-Demand Evidence (`P05`, `P06`, `P07`, `P08`, `P10`) | 24 Independent Subagent Reviews (3 per exploratory lab, 1 per ordinary project) | >= 3 authoritative references per project

## Exploratory R&D Official Verdicts (12 Seeds, V3 Verified)

| Slot | Project | Official Verdict | Key V3 Quantitative Findings |
| :--- | :--- | :--- | :--- |
| `P11` | `pca-vs-random-proj-jl-lab--gem10a8--p11` | **部分成立** | H1 confirmed (`99.86%` distortion cut on low-rank `r=12`, Achlioptas within `4.36%`); H2 refuted for unscaled PCA (`40.93%` vs `9.92%` isotropic), while V3 `PCA_Rescaled` beats GRP by `+2.58 pp` (`7.34%` vs `9.92%`). |
| `P12` | `bloom-filter-hash-corr-lab--gem10a8--p12` | **有条件成立** | At 50k probes/seed, KM double hashing cuts hash ops `71.4%` (`2.80x` wall-clock speedup) and stays within `<=1.79%` at `n in {1600,2400}`; linear correlation inflates FPR `29.46x`. At ultra-low `n=1000` (`0.059%` vs `0.067%`), relative diff is `13.56%` (within 1σ Poisson noise). |
| `P13` | `streaming-quantile-sketch-lab--gem10a8--p13` | **部分成立** | Under V3 strict `peak <= 200` working-memory Dunning `k1(q)` t-Digest, P99 error drops `91.42%` vs Reservoir (`2.41%` vs `28.08%`), but Fixed Histogram unexpectedly beats t-Digest on P99 when 500-item bootstrap brackets P99; Reservoir P50 error (`12.57%`) exceeds `5%`. |
| `P15` | `token-bucket-vs-gcra-limiter-lab--gem10a8--p15` | **部分成立** | Fixed Window suffers `1.687x` boundary-burst overshoot vs GCRA `0.843x`, **but** V3 proved `Token_Bucket(C=11) == GCRA(Tol=10)` with `0/12` mismatches (exact mathematical isomorphism), refuting H2's algorithmic claim. |

## Key V2 Independent Review -> V3 Fixes
- **P04 (CRITICAL)**: Both V1 Kakuro puzzles had 0 solutions -> replaced with Python-verified unique-solution 4x4 (7-cell) and 5x5 (10-cell) grids.
- **P02 (MAJOR)**: Added exact 3-adic Peano curve recursion verified for bijection & unit L1 step (`k=1..3`).
- **P05/P06/P07/P08/P10 (CRITICAL/MAJOR)**: Hardened IAM glob/Condition/NotPrincipal checks, DNS multi-string TXT & Ed25519 parsing, real `package-lock.json` SRI/resolved/hasInstallScript checks, Cookie `__Host-` empty `Domain=` bypass & duplicate-attribute checks, and quote-aware SQL lexing eliminating `%s` false positives.
- **P11/P12/P13/P15 (CRITICAL/MAJOR)**: Added `PCA_Rescaled` arm (P11), 50k probes + plot title fix (P12), strict `peak <= 200` Dunning `k1(q)` t-Digest + Pareto arm (P13), and `Token_Bucket_C11` isomorphism proof (P15).

## Environment Honesty
- All 7 HTML apps passed `node --check` + Node.js algorithmic checks (no Headless Chromium in sandbox; no fabricated browser screenshots).
- All 10 Python scripts passed V3 `--self-test` / numerical verification and 4/4 V3 `benchmark_plot.png` charts were visually inspected.
- Outbound `git push` and browser GitHub upload are blocked by sandbox/security policy; full local Git commits, merge to `main`, and `.bundle`/`.zip` archives are preserved.
