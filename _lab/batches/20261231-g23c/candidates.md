# Batch `20261231-g23c` Candidates, Reference Projects & Gap Analysis

- **Batch ID**: `20261231-g23c`
- **Branch**: `batch/20261231-g23c`
- **Target Quota**: 16 projects (`4` Exploration R&D `P01`–`P04`, `5` Real-Demand Security Auditors `P05`–`P09`, `7` Interactive/Visual/AI/Systems `P10`–`P16`)
- **Historical Deduplication**: Verified 0 overlap against all 352 existing projects on `main` (`f337bce`).

---

## Exploration R&D (`P01`–`P04`)

### P01 — `community-detection-louvain-vs-label-prop-vs-girvan-newman-bench--g23c--p01` (Domain F)
- **Objective**: Controlled multi-seed benchmark comparing Louvain modularity optimization, asynchronous Label Propagation (LPA), Girvan-Newman edge-betweenness divisive clustering, and Spectral Modularity clustering across Stochastic Block Models (SBM) over mixing regimes ($p_{\text{out}}/p_{\text{in}}$) and graph sizes.
- **Verified References**:
  1. Blondel et al. (2008), *Fast unfolding of communities in large networks*: https://arxiv.org/abs/0803.0476 | https://www.semanticscholar.org/paper/Fast-unfolding-of-communities-in-large-networks-Blondel-Guillaume/274a4b1b7ef7811c5cbf9a2127b7dbd21244122a
  2. Raghavan, Albert & Kumara (2007), *Near linear time algorithm to detect community structures in large-scale networks*: https://arxiv.org/abs/0709.2938 | https://link.aps.org/doi/10.1103/PhysRevE.76.036106
  3. Girvan & Newman (2002), *Community structure in social and biological networks*: https://www.pnas.org/doi/10.1073/pnas.122653799 | https://arxiv.org/abs/cond-mat/0112110
  4. NetworkX Community Algorithms Documentation: https://networkx.org/documentation/stable/reference/algorithms/community.html
- **Gap Analysis**: Library tutorials evaluate one algorithm at a time on Zachary's karate club without paired multi-seed mixing-parameter sweeps reporting NMI, exact Newman-Girvan modularity $Q$, and runtime scaling side by side.

### P02 — `variational-inference-meanfield-advi-vs-laplace-vs-mh-bench--g23c--p02` (Domain E)
- **Objective**: Compare Mean-Field Automatic Differentiation Variational Inference (ADVI), Full-Rank ADVI, Laplace Approximation, and Metropolis-Hastings MCMC on correlated Bayesian posteriors (2D correlated Gaussians and non-Gaussian skewed/banana posteriors), quantifying variance underestimation, mean/std error, KL divergence, and wall-clock runtime.
- **Verified References**:
  1. Blei, Kucukelbir & McAuliffe (2017), *Variational Inference: A Review for Statisticians*: https://arxiv.org/abs/1601.00670 | https://www.tandfonline.com/doi/abs/10.1080/01621459.2017.1285773 | http://www.cs.columbia.edu/~blei/papers/BleiKucukelbirMcAuliffe2016.pdf
  2. Ranganath, Gerrish & Blei (2014), *Black Box Variational Inference*: https://arxiv.org/abs/1401.0118 | http://proceedings.mlr.press/v33/ranganath14.pdf
  3. Metropolis et al. (1953), *Equation of State Calculations by Fast Computing Machines*: https://pubs.aip.org/aip/jcp/article/21/6/1087/202680/Equation-of-State-Calculations-by-Fast-Computing | https://bayes.wustl.edu/Manual/EquationOfState.pdf
  4. Hastings (1970), *Monte Carlo Sampling Methods Using Markov Chains and Their Applications*: https://academic.oup.com/biomet/article-abstract/57/1/97/284580
- **Gap Analysis**: Textbook VI derivations rarely quantify the exact correlation threshold $\rho$ where mean-field ADVI variance collapse overtakes Laplace and MH under matched compute budgets.

### P03 — `bin-packing-ffd-vs-bfd-vs-next-fit-vs-ilp-bench--g23c--p03` (Domain G)
- **Objective**: Benchmark 1D Bin Packing algorithms—Next Fit (NF), First Fit (FF), First Fit Decreasing (FFD), Best Fit Decreasing (BFD), and an Exact Branch-and-Bound / ILP Lower-Bound solver—across uniform, heavy-tail, and triplet-hard distributions, measuring bin count ratio vs. $L_1$/exact optimum and runtime.
- **Verified References**:
  1. Johnson (1973), *Near-Optimal Bin Packing Algorithms* (MIT PhD Thesis): https://dspace.mit.edu/entities/publication/b6bde6a7-fedf-4f2a-9184-24318ff54c85 | https://dspace.mit.edu/bitstreams/95b8e569-bf5a-40ac-a6f8-018bf98eb76c/download
  2. Johnson (1974), *Fast Algorithms for Bin Packing* (JCSS Vol. 8 DBLP): https://www.sigmod.org/publications/dblp/db/journals/jcss/jcss8.html
  3. Lee & Lee (1985), *A Simple On-Line Bin-Packing Algorithm* (secondary reference): https://d-nb.info/1365945634/34
  4. Martello & Toth (1990), *Knapsack Problems: Algorithms and Computer Implementations*: http://yalma.fime.uanl.mx/~roger/work/teaching/class_MILP/Docs/1990%20Knapsack%20Problems.pdf
- **Gap Analysis**: Online heuristic comparisons typically omit hard triplet instances and exact optimal/ILP baselines, obscuring where FFD/BFD achieve optimality versus where they hit worst-case gaps.

### P04 — `nonlinear-least-squares-gauss-newton-vs-lm-vs-dogleg-vs-trf-bench--g23c--p04` (Domain F)
- **Objective**: Benchmark Gauss-Newton (GN), Levenberg-Marquardt (LM), Powell Dogleg, and Trust-Region Reflective (TRF) on nonlinear least-squares problems (Rosenbrock, ill-conditioned exponential decay, and bounded parameter fitting), comparing convergence rate, residual norm, Jacobian evaluations, and robustness to poor initialization.
- **Verified References**:
  1. Levenberg (1944), *A Method for the Solution of Certain Non-Linear Problems in Least Squares*: https://www.semanticscholar.org/paper/A-METHOD-FOR-THE-SOLUTION-OF-CERTAIN-NON-%E2%80%93-LINEAR-Levenberg/b1afd5740cdb03295f14e6c993b8d36844956dce
  2. Marquardt (1963), *An Algorithm for Least-Squares Estimation of Nonlinear Parameters*: https://epubs.siam.org/doi/10.1137/0111030
  3. Branch, Coleman & Li (1999), *A Subspace, Interior, and Conjugate Gradient Method for Large-Scale Bound-Constrained Minimization Problems*: https://epubs.siam.org/doi/10.1137/S1064827595289108
  4. Moré (1978), *The Levenberg-Marquardt Algorithm: Implementation and Theory*: https://cir.nii.ac.jp/crid/1360574092887766016
  5. SciPy `scipy.optimize.least_squares` Reference: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html
- **Gap Analysis**: Black-box solver calls hide why pure Gauss-Newton diverges on ill-conditioned or far-from-solution starts while LM/Dogleg/TRF maintain monotonic decrease; a transparent from-scratch harness exposes per-iteration damping and trust-radius dynamics.

---

## Real-Demand Security Auditors (`P05`–`P09`)

### P05 — `paperless-ngx-env-compose-secret-auth-ocr-security-auditor--g23c--p05` (Domain C)
- **Demand Evidence**:
  - CVE-2026-71244: https://github.com/advisories/GHSA-666w-8983-6664
  - GHSA-24x5-wp64-9fcc: https://github.com/paperless-ngx/paperless-ngx/security/advisories/GHSA-24x5-wp64-9fcc
  - GHSA-g6fw-vp8x-gr4j: https://github.com/paperless-ngx/paperless-ngx/security/advisories/GHSA-g6fw-vp8x-gr4j
  - CVE-2024-35184: https://github.com/paperless-ngx/paperless-ngx/security/advisories/GHSA-72w4-hxqq-c256
- **Official References**:
  1. https://docs.paperless-ngx.com/configuration/
  2. https://docs.paperless-ngx.com/setup/
  3. https://docs.paperless-ngx.com/migration-v3/
  4. https://docs.paperless-ngx.com/authentication/
- **Gap Analysis**: Self-hosted Paperless-ngx deployments frequently expose weak `PAPERLESS_SECRET_KEY`, `PAPERLESS_DEBUG=true`, permissive `ALLOWED_HOSTS`/`CORS_ALLOWED_HOSTS`, `AUTO_LOGIN_USERNAME`, or unauthenticated Redis/DB bindings in `docker-compose.yml`/`.env`; no dedicated offline CLI auditor with SARIF 2.1.0 output exists.

### P06 — `immich-env-compose-jwt-db-redis-cors-security-auditor--g23c--p06` (Domain C)
- **Demand Evidence**:
  - CVE-2026-105764: https://github.com/immich-app/immich/security/advisories/GHSA-q89f-h332-8q2h
  - GHSA-24fq-72x8-v7hm: https://github.com/immich-app/immich/security/advisories/GHSA-24fq-72x8-v7hm
  - CVE-2026-53662: https://nvd.nist.gov/vuln/detail/CVE-2026-53662
  - CVE-2025-43856: https://nvd.nist.gov/vuln/detail/CVE-2025-43856
- **Official References**:
  1. https://docs.immich.app/install/environment-variables/
  2. https://docs.immich.app/install/docker-compose
  3. https://docs.immich.app/administration/reverse-proxy/
  4. https://docs.immich.app/guides/remote-access
- **Gap Analysis**: Immich `.env` and `docker-compose.yml` stacks often retain default `DB_PASSWORD=postgres`, exposed Postgres/Redis host ports, unpinned `:release` tags, or weak JWT/CORS settings; an offline static auditor with SARIF 2.1.0 catches misconfigurations pre-deploy.

### P07 — `ghost-config-production-json-auth-tls-mail-security-auditor--g23c--p07` (Domain C)
- **Demand Evidence**:
  - CVE-2026-26980: https://github.com/advisories/GHSA-w52v-v783-gw97
  - CVE-2026-29053: https://github.com/advisories/GHSA-cgc2-rcrh-qr5x
  - CVE-2026-70593: https://github.com/advisories/GHSA-cjc9-q5gf-327p
  - GHSA-wjx2-9fpq-8997: https://github.com/TryGhost/Ghost-CLI/security/advisories/GHSA-wjx2-9fpq-8997
  - CVE-2023-40028: https://github.com/advisories/GHSA-9c9v-w225-v5rg
- **Official References**:
  1. https://docs.ghost.org/config
  2. https://docs.ghost.org/security
  3. https://docs.ghost.org/hosting
  4. https://docs.ghost.org/install/docker
- **Gap Analysis**: Ghost `config.production.json` files commonly ship with `http://` site URLs, `0.0.0.0` server bindings, disabled brute-force spam protection, plaintext SMTP/DB credentials, or insecure TLS `rejectUnauthorized: false`; offline SARIF auditing prevents production regressions.

### P08 — `strapi-env-jwt-admin-cors-security-auditor--g23c--p08` (Domain C)
- **Demand Evidence**:
  - CVE-2026-27886: https://github.com/advisories/GHSA-rjg2-95x7-8qmx
  - Strapi 2026 Security Disclosure: https://strapi.io/blog/security-disclosure-of-vulnerabilities-cve-2025-64526-cve-2026-22599-cve-2026-22706-cve-2026-22707-and-cve-2026-27886
  - Strapi Oct 2025 Security Disclosure: https://strapi.io/blog/security-disclosure-of-vulnerabilities-cve-october-2025
  - Strapi Sept 2023 Security Disclosure: https://strapi.io/blog/security-disclosure-of-vulnerabilities-cve-sept-2023
- **Official References**:
  1. https://docs.strapi.io/cms/configurations/environment
  2. https://docs.strapi.io/cms/installation/docker
  3. https://docs.strapi.io/cms/features/users-permissions
  4. https://docs.strapi.io/cms/configurations/database
- **Gap Analysis**: Strapi `.env` deployments frequently keep template `APP_KEYS`, `ADMIN_JWT_SECRET`, `API_TOKEN_SALT`, `TRANSFER_TOKEN_SALT`, `JWT_SECRET`, `DATABASE_SSL=false`, or `NODE_ENV=development`; an offline CLI auditor flags all secret and transport flaws with SARIF 2.1.0.

### P09 — `directus-env-secret-cors-rate-limit-security-auditor--g23c--p09` (Domain C)
- **Demand Evidence**:
  - CVE-2026-61835: https://github.com/advisories/GHSA-j5h6-vqc3-phqh
  - CVE-2026-26185: https://github.com/advisories/GHSA-jr94-gj3h-c8rf
  - CVE-2025-55746: https://github.com/advisories/GHSA-mv33-9f6j-pfmc
  - Directus Advisories Index: https://github.com/directus/directus/security/advisories
- **Official References**:
  1. https://directus.com/docs/configuration/security-limits
  2. https://directus.io/docs/guides/security/best-practices
  3. https://directus.com/docs/configuration/intro
  4. https://directus.com/docs/configuration/auth-sso
- **Gap Analysis**: Directus `.env` / compose deployments routinely misconfigure `SECRET`, `KEY`, `CORS_ORIGIN=*`, `RATE_LIMITER_ENABLED=false`, `REFRESH_TOKEN_COOKIE_SECURE=false`, or default `ADMIN_PASSWORD`; an offline SARIF 2.1.0 auditor closes this pre-deploy verification gap.

---

## Interactive, Visual, AI & Systems (`P10`–`P16`)

### P10 — `shallow-water-saint-venant-wave-sandbox--g23c--p10` (Domain A)
- **References**:
  1. https://en.wikipedia.org/wiki/Shallow_water_equations
  2. https://www.cambridge.org/core/books/finite-volume-methods-for-hyperbolic-problems/97D5D1ACB1926DA1D4D52EAD6909E2B9
  3. https://en.wikipedia.org/wiki/Courant%E2%80%93Friedrichs%E2%80%93Lewy_condition
  4. https://en.wikipedia.org/wiki/Lax%E2%80%93Friedrichs_method
- **Gap Analysis**: Combines a Python conservation-verified 2D Lax-Friedrichs Saint-Venant engine with an interactive HTML5 Canvas wave tank featuring live dam-break/drop triggers, CFL monitor, and mass/energy diagnostics.

### P11 — `masyu-pearl-loop-csp-solver-studio--g23c--p11` (Domain A)
- **References**:
  1. https://en.wikipedia.org/wiki/Masyu
  2. https://www.nikoli.co.jp/en/puzzles/masyu/
  3. https://www.researchgate.net/publication/2532689_Pearl_Puzzles_are_NP-complete
- **Gap Analysis**: Pairs an exact backtracking CSP Masyu single-loop solver (enforcing white/black pearl turn-straight rules and single connected loop topology) with an interactive browser puzzle studio.

### P12 — `wireworld-cellular-automaton-logic-loom--g23c--p12` (Domain B)
- **References**:
  1. https://en.wikipedia.org/wiki/Wireworld
  2. https://www.quinapalus.com/wi-index.html
  3. https://www.quinapalus.com/wires0.html
  4. https://mathworld.wolfram.com/WireWorld.html
- **Gap Analysis**: Unifies a deterministic 4-state Wireworld engine (with verified diode, clock, and XOR/OR gate presets) and an interactive HTML5 Canvas logic loom for live signal-pulse inspection.

### P13 — `polygon-clipping-sutherland-hodgman-inspector--g23c--p13` (Domain D)
- **References**:
  1. https://www.semanticscholar.org/paper/Reentrant-polygon-clipping-Sutherland-Hodgman/d1b8047f4eec115525664a276ca0d8c8fee50957
  2. https://en.wikipedia.org/wiki/Sutherland%E2%80%93Hodgman_algorithm
  3. https://observablehq.com/@mbostock/sutherland-hodgman-clipping
- **Gap Analysis**: Implements step-by-step half-plane Sutherland-Hodgman polygon clipping with exact signed-area and vertex-count tracking plus an interactive Canvas half-plane inspector.

### P14 — `kernel-ridge-vs-epsilon-svr-dual-smo-sim--g23c--p14` (Domain E)
- **References**:
  1. https://alex.smola.org/papers/2004/SmoSch04.pdf
  2. https://scikit-learn.org/stable/modules/generated/sklearn.kernel_ridge.KernelRidge.html
  3. https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVR.html
  4. https://scikit-learn.org/stable/modules/kernel_ridge.html
- **Gap Analysis**: Pure-NumPy side-by-side comparison of closed-form Kernel Ridge Regression (L2 loss, dense dual) vs. $\varepsilon$-insensitive SVR solved via dual projected coordinate/SMO optimization (sparse support vectors, outlier robustness).

### P15 — `red-black-tree-llrb-self-balancing-bst-engine--g23c--p15` (Domain G)
- **References**:
  1. https://sedgewick.io/wp-content/themes/sedgewick/papers/2008LLRB.pdf
  2. https://sedgewick.io/wp-content/themes/sedgewick/papers/1978Dichromatic.pdf
  3. https://en.wikipedia.org/wiki/Red%E2%80%93black_tree
  4. https://en.wikipedia.org/wiki/Left-leaning_red%E2%80%93black_tree
- **Gap Analysis**: Implements Sedgewick's 2008 Left-Leaning Red-Black Tree (insert, delete, range query, rank/select) with an automated invariant verifier checking BST order, no right-leaning red links, no consecutive red links, and uniform black-height.

### P16 — `rfc6455-websocket-frame-codec-masking-engine--g23c--p16` (Domain G)
- **References**:
  1. https://www.rfc-editor.org/info/rfc6455/
  2. https://datatracker.ietf.org/doc/rfc6455/history/
  3. https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API/Writing_WebSocket_servers
- **Gap Analysis**: Pure-Python RFC 6455 WebSocket frame encoder/decoder supporting 7-bit, 16-bit, and 64-bit extended payload lengths, XOR masking/unmasking, fragmentation reassembly, control-frame validation, and `Sec-WebSocket-Accept` handshake computation.
