# Batch 20261230-g9k4 — Verified Candidates, References & Real-Demand Evidence

Generated on `2026-12-30` for **Gemini Random 自主研发实验室** (Batch 9, zero overlap with 128 prior projects in Batches 1–8).

## Exploration R&D Projects (P01–P04)

### P01: `ode-stiff-rk45-vs-bdf-vs-radau-robertson-lab--g9k4--p01`
- References:
  - SciPy `solve_ivp` Manual: https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html
  - Hairer Testset of Stiff ODEs (UNIGE): https://www.unige.ch/~hairer/testset/testset.html
  - Hairer & Wanner *Stiff differential equations solved by Radau methods*: https://www.unige.ch/~hairer/preprints/coimbra.pdf
  - INdAM Bari *Test Set for Initial Value Problem Solvers*: http://archimede.dm.uniba.it/~testset/CWI_reports/testset2003r22.pdf
  - `jrenaud90/CyRK` Releases: https://github.com/jrenaud90/CyRK/releases
- Gap focus: Compare explicit (`RK45`, `DOP853`) vs implicit (`BDF`, `Radau` IIA) across identical `rtol`/`atol` sweeps reporting `nfev`, `njev`, `nlu`, warmed median runtime, scaled error vs exact reference, and mass conservation drift ($y_1+y_2+y_3=1$).

### P02: `rope-vs-alibi-vs-yarn-length-extrapolation-lab--g9k4--p02`
- References:
  - Vaswani et al. (2017) *Attention Is All You Need*: https://arxiv.org/abs/1706.03762
  - Su et al. (2021) *RoFormer / RoPE*: https://arxiv.org/abs/2104.09864
  - Press, Smith & Lewis (2021) *ALiBi*: https://arxiv.org/abs/2108.12409
  - Chen et al. (2023) *Positional Interpolation*: https://arxiv.org/abs/2306.15595
  - Peng et al. (2023/2026) *YaRN*: https://arxiv.org/abs/2309.00071
- Gap focus: Pair associative-recall accuracy with target attention mass and entropy drift across $1\times$–$8\times$ length extrapolation ($L=64 \to 512$).

### P03: `scheduler-cfs-vs-eevdf-vs-mlfq-vs-wfq-bench--g9k4--p03`
- References:
  - OSTEP *MLFQ*: https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf
  - Linux Kernel Docs *CFS Scheduler*: https://docs.kernel.org/scheduler/sched-design-CFS.html
  - Linux Kernel Docs *EEVDF Scheduler*: https://docs.kernel.org/scheduler/sched-eevdf.html
  - Stoica & Abdel-Wahab (1995) *EEVDF*: https://os-gei-udl-2526-105012.github.io/course/readings/eevdf.pdf
  - LWN.net (Apr 2024) *Completing the EEVDF scheduler*: https://lwn.net/Articles/969504/
- Gap focus: Evaluate interactive tail latency (p50/p99), weighted Jain fairness, context switches, and virtual-deadline eligibility under mixed hogs and latency-sensitive short slices.

### P04: `calib-temperature-vs-platt-vs-isotonic-ece-lab--g9k4--p04`
- References:
  - Guo et al. (2017) *On Calibration of Modern Neural Networks*: https://arxiv.org/abs/1706.04599
  - Platt (1999) *Probabilistic Outputs for SVMs*: https://home.cs.colorado.edu/~mozer/Teaching/syllabi/6622/papers/Platt1999.pdf
  - scikit-learn Probability Calibration Docs: https://scikit-learn.org/stable/modules/calibration.html
  - Nixon et al. (2019) *Measuring Calibration in Deep Learning*: https://arxiv.org/abs/1904.01685
  - `gpleiss/temperature_scaling`: https://github.com/gpleiss/temperature_scaling
- Gap focus: Strictly disjoint calibration/test evaluation combining ECE, Brier, NLL, sample-size overfitting ablation ($N_{\text{cal}} \in \{50..1500\}$), and distribution-shift bias regimes.

## Real-Demand Utility CLIs (P05–P09)

### P05: `caddyfile-reverse-proxy-security-auditor--g9k4--p05`
- References: https://caddyserver.com/docs/caddyfile/directives/reverse_proxy · https://caddyserver.com/docs/caddyfile/directives/header · https://caddyserver.com/docs/automatic-https · https://caddyserver.com/docs/quick-starts/reverse-proxy
- Real-Demand Issues (2025–2026):
  - https://github.com/caddyserver/caddy/issues/8568 (2026-12-20)
  - https://github.com/caddyserver/caddy/issues/7311 (2025-10-17)
  - https://github.com/caddyserver/caddy/issues/6936 (2025-04-03)
  - https://github.com/caddyserver/caddy/issues/6783 (2025-01-10)

### P06: `cargo-toml-lock-supplychain-auditor--g9k4--p06`
- References: https://github.com/embarkstudios/cargo-deny · https://github.com/mozilla/cargo-vet · https://github.com/Pnwcomputers/ULTIMATE-CYBERSECURITY-MASTER-GUIDE/blob/main/Rust/cargo-crates-and-supply-chain.md
- Real-Demand Issues (2025–2026):
  - https://github.com/rustsec/rustsec/issues/1779 (2026-11-25)
  - https://github.com/EmbarkStudios/cargo-deny/issues/931 (2026-11-23)
  - https://github.com/EmbarkStudios/cargo-deny/issues/829 (2026-02-10)
  - https://github.com/rust-lang/cargo/issues/15960 (2025-09-12)

### P07: `haproxy-cfg-tls-acl-security-auditor--g9k4--p07`
- References: https://github.com/haproxy/haproxy · https://www.haproxy.com/documentation/haproxy-configuration-manual/latest/ · https://gist.github.com/ndavison/4c69a2c164b2125cd6685b7d5a3c135b
- Real-Demand Issues (2023–2026):
  - https://github.com/haproxy/haproxy/issues/3637 (2026-12-18)
  - https://github.com/haproxy/haproxy/issues/2988 (2025-05-28)
  - https://github.com/haproxy/haproxy/issues/2928 (2025-04-11)
  - https://github.com/haproxy/haproxy/issues/2306 (2023-10-02)

### P08: `vite-config-bundle-security-auditor--g9k4--p08`
- References: https://github.com/vitejs/vite · https://github.com/vitejs/vite/blob/main/docs/config/server-options.md · https://github.com/vitejs/vite/security/advisories/GHSA-vg6x-rcgg-rjx6 · https://safeguard.sh/resources/blog/vite-dev-server-host-and-allowedhosts-is-it-safe-to-expose
- Real-Demand Issues (2024–2025):
  - https://github.com/vitejs/vite/issues/20416 (2025-07-16)
  - https://github.com/vitejs/vite/issues/19345 (2025-02-03)
  - https://github.com/vitejs/vite/issues/16686 (2024-05-15)
  - https://github.com/vitejs/vite/issues/15945 (2024-02-17)

### P09: `dns-zonefile-spf-dmarc-security-auditor--g9k4--p09`
- References: https://github.com/Logihertz-Systems-OPC-Pvt-Ltd/lh-dns-guardian · https://github.com/sr00t3d/cpanel-dns-audit · https://github.com/sajidhussainraza/dns-security-checker · https://dmarc.ai/academy/spf-record-best-practices-for-modern-email-security/
- Real-Demand Issues (2023–2024):
  - https://github.com/domainaware/checkdmarc/issues/142 (2024-07-31)
  - https://github.com/rspamd/rspamd/issues/4996 (2024-05-30)
  - https://github.com/internetstandards/Internet.nl/issues/1336 (2024-03-15)
  - https://github.com/cisagov/trustymail/issues/140 (2023-06-19)

## Interactive, Creative, AI & Systems Projects (P10–P16)

- **P10** `ik-fabrik-vs-ccd-robot-arm-sandbox--g9k4--p10`: https://www.andreasaristidou.com/publications/papers/FABRIK.pdf · https://andreasaristidou.com/FABRIK · https://github.com/chFleschutz/inverse-kinematics-algorithms · https://github.com/stuxnet33/inverse-kinematics · https://github.com/ekorudiawan/CCD-Inverse-Kinematics-2D
- **P11** `sudoku-dlx-exact-cover-studio--g9k4--p11`: https://arxiv.org/abs/cs/0011047 · https://github.com/nstagman/algx_visualizer · https://github.com/bluss/dlx · https://github.com/PseudoFish/Hodoku
- **P12** `chladni-nodal-plate-synth-loom--g9k4--p12`: https://github.com/d3/d3-contour · https://github.com/hilbertcube/Chladni-Patterns-Generator · https://github.com/rolandblok/FastMarchingTopoPlot · https://uwaterloo.ca/computational-mathematics/sites/default/files/uploads/documents/linqi_shao_report_pdf_1.pdf
- **P13** `isometric-voxel-csg-svg-studio--g9k4--p13`: https://github.com/meodai/heerich · https://github.com/elchininet/isometric · https://github.com/evanw/csg.js/ · https://github.com/elalish/manifold
- **P14** `rag-hyde-vs-bm25-vs-colbert-late-sim--g9k4--p14`: https://arxiv.org/abs/2004.12832 · https://github.com/stanford-futuredata/colbert · https://github.com/lightonai/pylate · https://github.com/rawat2511/rag
- **P15** `two-phase-commit-vs-saga-compensation-sim--g9k4--p15`: https://research.ibm.com/publications/transaction-management-in-the-r-distributed-database-management-system · https://github.com/Raminshiraz/raft-visualizer · https://github.com/vadiminshakov/committer · https://docs.temporal.io/design-patterns/saga-pattern
- **P16** `regex-backtrack-vs-thompson-pikevm-sim--g9k4--p16`: https://swtch.com/~rsc/regexp/regexp2.html · https://github.com/google/re2 · https://github.com/rust-lang/regex/blob/master/regex-automata/src/nfa/thompson/pikevm.rs · https://github.com/burntsushi/rebar
