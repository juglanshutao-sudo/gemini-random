# Gemini Random Batch 11 Acceptance Report (`20261230-gem-11d4`)

- **Batch ID**: `20261230-gem-11d4` (tag `gem11d4`, branch `batch/20261230-gem-11d4`)
- **Status**: `已完成` (16/16 projects, V0–V3 complete, 0% overlap against 160 prior projects)
- **Quotas**: 4/4 Exploratory R&D (`P11`, `P12`, `P13`, `P15`), 5/4 Real-Demand Evidence (`P05`, `P06`, `P07`, `P08`, `P10`), 24/24 Independent Subagent Reviews (3 per exploratory, 1 per ordinary), ≥3 authoritative references per project.
- **Cumulative Repository Total**: **11 Batches / 176 Projects** (44 Exploratory, 55 Real-Demand, 264 Independent Reviews).

## Exploratory R&D Official Verdicts (12 Seeds, V3 Verified)

| Slot | Project | Official Verdict | Key V3 Verified Metrics |
| :--- | :--- | :---: | :--- |
| `P11` | `kdtree-vs-balltree-ann-lab--gem11d4--p11` | **有条件成立** | D=2/4 max visited `5.64%` (≥94.36% pruning); D=16 KD `99.85%`; D=32 both `100.0%` (Ball-Tree total leaf+center `112.75%`); wall-clock ratio KD `9.77×` / Ball `17.7×` (caveated: Python recursion vs NumPy BLAS). |
| `P12` | `adaptive-simpson-vs-gauss-quad-lab--gem11d4--p12` | **部分成立** | Smooth analytic: GL cuts evals `99.96%` vs Trap & `96.15%` vs Simpson (H1 成立). Sharp peak σ=0.015: 16-panel Adaptive Simpson hits max err `2.07e-10` across 12/12 seeds but needs 520.7 evals vs Trap 129.0 (Euler-Maclaurin super-convergence) & GL 144.0 optimal (H2 已否证). |
| `P13` | `cuckoo-vs-robinhood-hash-lab--gem11d4--p13` | **部分成立** | α=0.85 (M=4096): Robin Hood keeps identical hit mean `3.97`, cuts hit P99 by `68.41%` and miss mean by `81.5%` (H1 成立). Cuckoo α=0.45 P99=`2.0` (0% fail); α=0.55 finite-size fail rate `66.7%` (<90% preregistered). |
| `P15` | `ewma-vs-cusum-drift-detect-lab--gem11d4--p15` | **部分成立** | max_t=4000 matched ARL₀ `379.45`/`366.9`/`365.29`. δ=0.5σ: EWMA Exact `-83.02%`, CUSUM `-76.82%` vs Shewhart (H1 成立). δ=3.0σ: Shewhart−EWMA_Exact=`+0.58` (H2 已否证 due to i=1 2.703σ threshold), while Shewhart−EWMA_Steady=`-0.76` restores Shewhart's lead. |

## Key V2 → V3 Fixes Applied & Re-Verified
- **P01**: Added Cross Orbit-Trap coloring mode (`#mode`) and aligned orbit overlay bailout (`256`) and iteration cap (`maxIter`).
- **P02** (CRITICAL): Replaced P2 Kite/Dart matrix with exact Penrose P3 Rhomb substitution (`gen-6`: `2330/1440 = 1.618056`).
- **P03** (CRITICAL): Added backtracking search to `solveNonogram`; both `heart` (5×5) and `rocket` (7×7) now solve uniquely (`0` unknowns).
- **P05 / P06 / P07 / P08 / P10** (Security & Linter Hardening): Fixed `http://localhost.evil.com` prefix bypasses via `urlparse`, generalized `scheme://user:pass@host` secret detection, fixed `your_.*` placeholder bypass, enforced exact SRI Base64 lengths + `//` protocol-relative checks, hardened `rm -rf /` regex + `@daily/@reboot` macro scanning.
- **P14 / P16**: Fixed bi-elliptic crossover `15.5815` + numerical bisection of `11.9388`; replaced `10**18` sentinel with `math.inf`.
- **P11 / P12 / P13 / P15**: Deduplicated Ball-Tree norm checks, seeded 16-panel Adaptive Simpson (eliminating 5/12 missed peaks), added Robin Hood miss-lookup early-exit benchmark, raised `max_t=4000` + added `EWMA_SteadyState` diagnostic arm.

## Environment Limitations (Recorded Honestly)
- Sandbox VM has no outbound internet (`git push` unavailable); GitHub web file upload is blocked by browser security policy; no Headless Chromium (HTML apps verified via Node.js `vm.Script` syntax + algorithmic assertions; matplotlib PNG charts visually inspected directly). Complete local Git bundle and zip archive are delivered for one-command local push.
