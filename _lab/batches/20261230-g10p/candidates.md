# Batch 20261230-g10p — Verified Candidates, References & Real-Demand Evidence

Generated on `2026-12-30` for **Gemini Random 自主研发实验室** (Batch 10, zero overlap with 144 prior projects in Batches 1–9).

## Exploration R&D Projects (P01–P04)

### P01: `quadrature-gauss-legendre-vs-clenshaw-curtis-vs-tanh-sinh-lab--g10p--p01`
- References:
  - Trefethen (2008) *Is Gauss Quadrature Better than Clenshaw–Curtis?*: https://epubs.siam.org/doi/10.1137/060659831
  - Takahasi & Mori (1974) *Double Exponential Formulas for Numerical Integration*: https://ems.press/content/serial-article-files/41766
  - SciPy `scipy.integrate.tanhsinh` Manual: https://docs.scipy.org/doc/scipy-1.18.0/reference/generated/scipy.integrate.tanhsinh.html
  - `mpmath` Numerical Integration Docs: https://mpmath.org/doc/current/calculus/integration.html
  - `sigma-py/quadpy`: https://github.com/sigma-py/quadpy
- Gap focus: Quantify accuracy-per-evaluation crossover among Composite Simpson, Gauss-Legendre, Clenshaw-Curtis, and Tanh-Sinh across analytic, endpoint-singular, and oscillatory integrands.

### P02: `dpo-vs-ipo-vs-kto-preference-alignment-lab--g10p--p02`
- References:
  - Rafailov et al. (2023) *Direct Preference Optimization (DPO)*: https://arxiv.org/abs/2305.18290
  - Azar et al. (2023) *IPO*: https://arxiv.org/abs/2310.12036
  - Ethayarajh et al. (2024) *KTO*: https://arxiv.org/abs/2402.01306
  - Meng et al. (2024) *SimPO*: https://arxiv.org/abs/2405.14734
  - `princeton-nlp/SimPO`: https://github.com/princeton-nlp/SimPO
- Gap focus: Isolate how preference label-flip noise and response-length confounding degrade win-rate, KL drift, and output length across DPO, IPO, KTO, and SimPO.

### P03: `string-search-kmp-vs-bmh-vs-twoway-vs-rabinkarp-bench--g10p--p03`
- References:
  - Crochemore & Perrin (1991) *Two-way string-matching*: https://www.semanticscholar.org/paper/Two-way-string-matching-Crochemore-Perrin/9f1d98a05e1d223b7f3e4b486cf6f0b27a80eb04
  - Horspool (1980) *Practical fast searching in strings*: https://www.semanticscholar.org/paper/Practical-fast-searching-in-strings-Horspool/d9863889cbb044af4dc2d6975f90e371faf8be7a
  - `BurntSushi/memchr`: https://github.com/BurntSushi/memchr
  - `glibc/string/str-two-way.h`: https://codebrowser.dev/glibc/glibc/string/str-two-way.h.html
  - `musl/src/string/memmem.c`: https://git.musl-libc.org/cgit/musl/tree/src/string/memmem.c
- Gap focus: Measure constant-space linear worst-case guarantees (Two-Way/KMP) vs sublinear average skips (BMH) and rolling-hash latency across prose, DNA, and periodic adversarial needles.

### P04: `causal-psm-vs-ipw-vs-aipw-doubly-robust-lab--g10p--p04`
- References:
  - Rosenbaum & Rubin (1983) *The central role of the propensity score*: https://academic.oup.com/biomet/article-abstract/70/1/41/240879
  - Robins, Rotnitzky & Zhao (1994) *AIPW / Doubly Robust Estimation*: https://www.researchgate.net/publication/239061317_Estimation_of_Regression_Coefficients_When_Some_Regressors_Are_Not_Always_Observed
  - Kang & Schafer (2007) *Demystifying Double Robustness*: https://arxiv.org/pdf/0804.2958
  - `py-why/dowhy`: https://github.com/py-why/dowhy
  - `microsoft/EconML` DR Spec: https://github.com/microsoft/EconML/blob/main/doc/spec/estimation/dr.rst
- Gap focus: Quantify ATE bias, variance, and convergence of Naive, PSM, Hajek IPW, and AIPW across correct, outcome-misspecified, propensity-misspecified, and positivity-stress regimes.

## Real-Demand Utility CLIs (P05–P09)

### P05: `traefik-router-tls-middleware-auditor--g10p--p05`
- References: https://doc.traefik.io/traefik/reference/install-configuration/configuration-options/ · https://doc.traefik.io/traefik/master/reference/install-configuration/entrypoints/ · https://doc.traefik.io/traefik/contributing/security-decisions/ · https://github.com/owlsecx/OTraefikX
- Real-Demand Issues (2023–2024):
  - https://github.com/traefik/traefik/issues/10986 (2024-08-07)
  - https://github.com/traefik/traefik/issues/10707 (2024-05-09)
  - https://github.com/traefik/traefik/issues/10432 (2024-02-14)
  - https://github.com/traefik/traefik/issues/10186 (2023-10-23)

### P06: `envoy-proxy-listener-rbac-security-auditor--g10p--p06`
- References: https://www.envoyproxy.io/docs/envoy/v1.35.11/operations/admin · https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/headers · https://www.envoyproxy.io/docs/envoy/latest/start/sandboxes/rbac · https://github.com/suzuki-shunsuke/github-action-validate-envoy-proxy
- Real-Demand Issues (2023–2024):
  - https://github.com/envoyproxy/envoy/issues/37140 (2024-11-14)
  - https://github.com/envoyproxy/envoy/issues/35421 (2024-07-24)
  - https://github.com/envoyproxy/envoy/issues/34241 (2024-05-19)
  - https://github.com/envoyproxy/envoy/issues/29769 (2023-09-21)

### P07: `nextjs-config-headers-security-auditor--g10p--p07`
- References: https://nextjs.org/docs/app/guides/content-security-policy · https://nextjs.org/docs/pages/api-reference/config/next-config-js/headers · https://nextjs.org/docs/app/api-reference/components/image · https://nextjs.org/docs/app/guides/environment-variables
- Real-Demand Issues (2025–2026):
  - https://github.com/vercel/next.js/issues/100299 (2026-10-16)
  - https://github.com/vercel/next.js/issues/89894 (2026-02-12)
  - https://github.com/vercel/next.js/issues/83089 (2025-08-27)
  - https://github.com/vercel/next.js/issues/78815 (2025-05-03)

### P08: `wireguard-wg-quick-config-security-auditor--g10p--p08`
- References: https://manpages.ubuntu.com/manpages/resolute/man8/wg-quick.8.html · https://github.com/pirate/wireguard-docs · https://github.com/jstokke/wireguard-doctor · https://github.com/angristan/wireguard-install
- Real-Demand Issues (2023–2025):
  - https://github.com/wg-easy/wg-easy/issues/2171 (2025-09-18)
  - https://github.com/wg-easy/wg-easy/issues/1927 (2025-06-05)
  - https://github.com/angristan/wireguard-install/issues/538 (2025-01-19)
  - https://github.com/angristan/wireguard-install/issues/474 (2023-09-01)

### P09: `prometheus-alertmanager-rules-auditor--g10p--p09`
- References: https://github.com/cloudflare/pint · https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/ · https://prometheus.io/docs/alerting/latest/configuration/ · https://github.com/samber/awesome-prometheus-alerts
- Real-Demand Issues (2024–2026):
  - https://github.com/prometheus/alertmanager/issues/5805 (2026-12-02)
  - https://github.com/prometheus/prometheus/issues/19432 (2026-08-16)
  - https://github.com/prometheus/alertmanager/issues/3920 (2024-07-09)
  - https://github.com/cloudflare/pint/issues/966 (2024-04-29)

## Interactive, Creative, AI & Systems Projects (P10–P16)

- **P10** `softbody-spring-mass-pressure-sandbox--g10p--p10`: https://www.researchgate.net/publication/228574502_How_to_implement_a_pressure_soft_body_model · https://arxiv.org/abs/physics/0407003 · https://github.com/nathanielbrookes/PressureSoftBodyPhysics · https://github.com/smacke/pressure-softbody
- **P11** `lights-out-gf2-gaussian-elimination-studio--g10p--p11`: https://www.tandfonline.com/doi/abs/10.1080/0025570X.1998.11996658 · https://www.jaapsch.net/puzzles/lights.htm · https://github.com/pmneila/Lights-Out · https://github.com/TheLouisMahdi/lights-out-gf2-solver
- **P12** `truchet-tiles-multiscale-weave-loom--g10p--p12`: http://www.archive.bridgesmathart.org/2018/bridges2018-39.pdf · https://christophercarlson.com/portfolio/multi-scale-truchet-patterns/ · https://github.com/DRynne/Multiscale-Truchet · https://github.com/evoluteur/truchet-tiles
- **P13** `pixel-art-marching-contour-svg-vectorizer--g10p--p13`: https://potrace.sourceforge.net/potrace.pdf · https://github.com/jankovicsandras/imagetracerjs · https://github.com/ValentinFrancois/pixels2svg · https://en.wikipedia.org/wiki/Ramer%E2%80%93Douglas%E2%80%93Peucker_algorithm
- **P14** `gnn-gcn-vs-gat-vs-graphsage-oversmoothing-sim--g10p--p14`: https://arxiv.org/abs/1609.02907 · https://arxiv.org/abs/1710.10903 · https://arxiv.org/abs/1706.02216 · https://arxiv.org/abs/2303.10993
- **P15** `vector-clock-vs-hlc-causality-conflict-sim--g10p--p15`: https://lamport.azurewebsites.net/pubs/time-clocks.pdf · https://vs.inf.ethz.ch/publ/papers/VirtTimeGlobStates.pdf · https://cse.buffalo.edu/tech-reports/2014-04.pdf · https://github.com/cockroachdb/cockroach/blob/master/docs/design.md
- **P16** `reed-solomon-gf256-erasure-coding-sim--g10p--p16`: https://web.eecs.utk.edu/~jplank/plank/papers/CS-96-332.pdf · https://web.eecs.utk.edu/~jplank/plank/papers/CS-05-569.pdf · https://github.com/klauspost/reedsolomon · https://github.com/Backblaze/JavaReedSolomon · https://github.com/tomerfiliba-org/reedsolomon
