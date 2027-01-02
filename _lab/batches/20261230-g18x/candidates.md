# Batch `20261230-g18x` — 选题立项、参照调研与需求证据总表

- 批次号：`20261230-g18x`（第 18 批次，总作品数 `272 -> 288`）
- 配额核验：16 项全新作品（探索研发 `4` 项 `P01–P04`；公开可核验真实需求实用工具 `5` 项 `P05–P09`；原创交互/视觉/AI/系统体验 `7` 项 `P10–P16`），与历史 272 项零重复。

## P01–P04 探索研发项目（每项 ≥4 权威参照）

1. **P01 `pde-advection-upwind-vs-laxwendroff-vs-muscl-tvd-lab--g18x--p01`** (F, 探索研发)
   - LeVeque (2002), *Finite Volume Methods for Hyperbolic Problems* — https://www.cambridge.org/core/books/finite-volume-methods-for-hyperbolic-problems/97D5D1ACB1926DA1D4D52EAD6909E2B9
   - Sweby (1984), *High Resolution Schemes Using Flux Limiters for Hyperbolic Conservation Laws* — https://epubs.siam.org/doi/10.1137/0721062
   - Lax & Wendroff (1960), *Systems of Conservation Laws* — https://www.semanticscholar.org/paper/Systems-of-conservation-laws-Lax-Wendroff/02541eff61f72cb96cd3b5421e4aad5c22a7e712
   - Trefethen (2000), *Spectral Methods in MATLAB* — https://epubs.siam.org/doi/10.1137/1.9780898719598
   - 差距分析：在同一周期平流基准下联合量化光滑高斯收敛阶、间断方波总变差超额量 ΔTV（Lax-Wendroff 色散振荡 vs MUSCL-TVD 严格 TVD vs 谱方法吉布斯现象）与单线程耗时。

2. **P02 `nmf-mu-vs-hals-vs-pgd-vs-svd-factorization-lab--g18x--p02`** (E, 探索研发)
   - Lee & Seung (1999), *Learning the parts of objects by non-negative matrix factorization* — https://pubmed.ncbi.nlm.nih.gov/10548103/
   - Lee & Seung (2001), *Algorithms for Non-negative Matrix Factorization* — https://proceedings.neurips.cc/paper/1861-algorithms-for-non-negative-matrix-factorization.pdf
   - Cichocki & Phan (2009), *Fast Local Algorithms for Large Scale Nonnegative Matrix and Tensor Factorizations (HALS)* — https://globals.ieice.org/en_transactions/fundamentals/10.1587/transfun.E92.A.708/_p
   - Lin (2007), *Projected Gradient Methods for Nonnegative Matrix Factorization* — https://direct.mit.edu/neco/article/19/10/2756/7222/Projected-Gradient-Methods-for-Nonnegative-Matrix
   - scikit-learn `NMF` — https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.NMF.html
   - 差距分析：在共享随机初始化与固定墙钟/迭代预算下，跨稀疏部件、稠密含噪与病态谱机制同台对比 MU、HALS、PGD 与无约束 SVD 下界的重构误差、Hoyer 部件稀疏度与收敛速率。

3. **P03 `allpairs-sp-floydwarshall-vs-johnson-vs-repeated-dijkstra-bench--g18x--p03`** (G, 探索研发)
   - Johnson (1977), *Efficient Algorithms for Shortest Paths in Sparse Networks* — https://www.semanticscholar.org/paper/Efficient-Algorithms-for-Shortest-Paths-in-Sparse-Johnson/f11912649f48fd39cbf41fad0158b28b4ec6ac36
   - Floyd (1962), *Algorithm 97: Shortest path* — https://www.semanticscholar.org/paper/Algorithm-97%3A-Shortest-path-Floyd/bab268857baf555ea6d2c1f638857e28b4fd5aa5
   - NetworkX `floyd_warshall` — https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.dense.floyd_warshall.html
   - NetworkX `johnson` — https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.johnson.html
   - CP-Algorithms *Floyd-Warshall* — https://cp-algorithms.com/graph/all-pair-shortest-path-floyd-warshall.html
   - 差距分析：在稀疏正权图、稠密正权图与稀疏负权无环图上定量刻画 Floyd-Warshall（O(V³)）与 Johnson / Repeated Dijkstra 的实测交叉点与 95% t-CI 幂律指数。

4. **P04 `gp-acquisition-ei-vs-ucb-vs-pi-vs-thompson-lab--g18x--p04`** (E, 探索研发)
   - Srinivas et al. (2010), *Gaussian Process Optimization in the Bandit Setting (GP-UCB)* — https://arxiv.org/abs/0912.3995
   - Jones, Schonlau & Welch (1998), *Efficient Global Optimization (EI)* — https://www.ressources-actuarielles.net/ext/isfa/1226.nsf/9c8e3fd4d8874d60c1257052003eced6/f84f7ac703bf5862c12576d8002f5259/$file/jones98.pdf
   - Frazier (2018), *A Tutorial on Bayesian Optimization* — https://arxiv.org/abs/1807.02811
   - BoTorch `botorch.acquisition.analytic` — https://archive.botorch.org/v/latest/api/acquisition.html
   - 差距分析：在完全一致的 Exact GP 代理模型与固定评估预算下，对比 EI、GP-UCB、PI、Thompson Sampling 与 Random 在无噪/含噪 Branin-2D 与多峰 Ackley-2D 上的简单遗憾与单步延迟。

## P05–P09 公开可核验真实需求实用工具（每项 ≥3 需求证据 + ≥3 官方文档）

5. **P05 `minio-env-tls-iam-bucket-security-auditor--g18x--p05`** (C, 真实需求)
   - 需求证据：
     - https://github.com/minio/minio/security/advisories/GHSA-3rh2-v3gr-35p9 (2026-03-26 SSE metadata injection)
     - https://github.com/minio/minio/security/advisories/GHSA-jjjj-jwhf-8rgr (2025-10-16 session policy bypass)
     - https://nvd.nist.gov/vuln/detail/cve-2025-27414 (2025-02-28 SFTP auth bypass)
     - https://github.com/minio/minio/security/advisories/GHSA-cwq8-g58r-32hg (2024-12-14 IAM import privilege escalation)
     - https://github.com/minio/minio/issues/21186 (2025-04-14 Console TLS/root creds)
   - 官方参照：
     - https://docs.min.io/aistor/reference/aistor-server/settings/root-credentials/
     - https://docs.min.io/aistor/reference/aistor-server/settings/core/
     - https://docs.min.io/aistor/installation/linux/network-encryption/enable-tls-encryption/
     - https://docs.min.io/kms/

6. **P06 `loki-yaml-auth-retention-ring-security-auditor--g18x--p06`** (C, 真实需求)
   - 需求证据：
     - https://grafana.com/security/security-advisories/cve-2026-42129/ (2026-06-09 CVE-2026-42129 path traversal CVSS 7.7)
     - https://github.com/grafana/loki/issues/26464 (2026-11-13 `auth_enabled: false` org id)
     - https://github.com/grafana/loki/issues/21122 (2026-03-10 Loki 3.6.7 security report)
     - https://github.com/grafana/loki/issues/19197 (2025-09-15 `limits_config.reject_old_samples`)
   - 官方参照：
     - https://grafana.com/docs/loki/latest/configure/
     - https://grafana.com/docs/loki/latest/operations/authentication/
     - https://grafana.com/docs/loki/latest/operations/multi-tenancy/

7. **P07 `jenkins-jcasc-yaml-auth-csrf-agent-security-auditor--g18x--p07`** (C, 真实需求)
   - 需求证据：
     - https://www.jenkins.io/security/advisory/2026-11-25/ (2026-11-25 SECURITY-4429 / CVE-2026-136840 JCasC arbitrary file read)
     - https://github.com/jenkinsci/configuration-as-code-plugin/issues/2228 (2023-03-13 `agentProtocols`/`authorizationStrategy`/`crumbIssuer`)
     - https://github.com/jenkinsci/configuration-as-code-plugin/issues/2187 (2023-01-02 `authorizationStrategy` fallback)
   - 官方参照：
     - https://plugins.jenkins.io/configuration-as-code/
     - https://github.com/jenkinsci/configuration-as-code-plugin/blob/master/docs/features/secrets.adoc
     - https://www.jenkins.io/doc/book/security/managing-security/
     - https://www.jenkins.io/doc/book/security/csrf-protection/

8. **P08 `frp-frps-toml-auth-dashboard-tls-security-auditor--g18x--p08`** (C, 真实需求)
   - 需求证据：
     - https://github.com/fatedier/frp/security/advisories/GHSA-26gq-p25f-99cp (2026-07-23 CVE-2026-73564 sshTunnelGateway DoS)
     - https://github.com/fatedier/frp/issues/4989 (2025-09-20 `auth.token` + OIDC)
     - https://github.com/fatedier/frp/issues/4538 (2024-11-15 `transport.tls.force`, `auth.token`, `allowPorts`)
     - https://github.com/fatedier/frp/issues/3704 (2023-10-19 default `tls.force = false`)
   - 官方参照：
     - https://gofrp.org/en/docs/reference/server-configures/
     - https://gofrp.org/en/docs/features/common/network/network-tls/
     - https://gofrp.org/en/docs/features/common/authentication/
     - https://github.com/fatedier/frp/blob/dev/conf/frps_full_example.toml

9. **P09 `gitea-app-ini-auth-webhook-ssrf-security-auditor--g18x--p09`** (C, 真实需求)
   - 需求证据：
     - https://github.com/go-gitea/gitea/security/advisories/GHSA-m6qc-j894-7h9r (2026-07-13 CVE-2026-58433 missing authorization)
     - https://github.com/go-gitea/gitea/security/advisories/GHSA-q423-49rw-g9mh (2026-07-13 stale watch leak)
     - https://github.com/go-gitea/gitea/issues/39760 (2026-10-13 `ALLOWED_HOST_LIST` SSRF private IP)
     - https://github.com/go-gitea/gitea/issues/35828 (2025-11-03 `DISABLE_REGISTRATION` config)
     - https://github.com/go-gitea/gitea/issues/32420 (2024-11-04 webhook `ALLOWED_HOST_LIST`)
   - 官方参照：
     - https://docs.gitea.com/administration/config-cheat-sheet
     - https://docs.gitea.com/administration/https-setup
     - https://docs.gitea.com/usage/webhooks

## P10–P16 原创交互/视觉/AI/系统体验项目（每项 ≥3 权威参照）

10. **P10 `magnetic-lorentz-cyclotron-mirror-sandbox--g18x--p10`** (A, 原创体验)
    - https://pubs.aip.org/aip/pop/article-abstract/20/8/084503/317652
    - https://en.wikipedia.org/wiki/Lorentz_force
    - https://en.wikipedia.org/wiki/Magnetic_mirror
    - https://en.wikipedia.org/wiki/Particle-in-cell
11. **P11 `star-battle-two-not-touch-csp-solver-studio--g18x--p11`** (A, 原创体验)
    - https://www.puzzles.wiki/wiki/Star_Battle
    - https://en.wikipedia.org/wiki/Constraint_satisfaction_problem
    - https://en.wikipedia.org/wiki/Look-ahead_(backtracking)
    - https://www.cs.toronto.edu/~fbacchus/Papers/BGCP95.pdf
12. **P12 `voronoi-lloyd-relaxation-stained-glass-loom--g18x--p12`** (B, 原创体验)
    - https://epubs.siam.org/doi/10.1137/S0036144599352836
    - https://www.semanticscholar.org/paper/Least-squares-quantization-in-PCM-Lloyd/9241ea3d8cb85633d314ecb74b31567b8e73f6af
    - https://en.wikipedia.org/wiki/Lloyd%27s_algorithm
    - https://en.wikipedia.org/wiki/Voronoi_diagram
13. **P13 `hermite-kochanek-bartels-tcb-spline-studio--g18x--p13`** (D, 原创体验)
    - https://www.engr.colostate.edu/ECE455/Readings/TCB.pdf
    - https://en.wikipedia.org/wiki/Kochanek%E2%80%93Bartels_spline
    - https://en.wikipedia.org/wiki/Cubic_Hermite_spline
14. **P14 `hmm-baum-welch-em-logspace-sim--g18x--p14`** (E, 原创体验)
    - https://www.cs.ubc.ca/~murphyk/Bayes/rabiner.pdf
    - https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-41/issue-1/A-Maximization-Technique-Occurring-in-the-Statistical-Analysis-of-Probabilistic/10.1214/aoms/1177697196.short
    - https://en.wikipedia.org/wiki/Baum%E2%80%93Welch_algorithm
15. **P15 `quadtree-vs-spatial-hash-broadphase-sim--g18x--p15`** (G, 原创体验)
    - https://matthias-research.github.io/pages/publications/tetraederCollision.pdf
    - http://www.r-5.org/files/books/computers/algo-list/realtime-3d/Christer_Ericson-Real-Time_Collision_Detection-EN.pdf
    - https://en.wikipedia.org/wiki/Quadtree
    - https://en.wikipedia.org/wiki/Sweep_and_prune
16. **P16 `aho-corasick-vs-commentz-walter-multipatt-sim--g18x--p16`** (G, 原创体验)
    - https://cr.yp.to/bib/1975/aho.pdf
    - https://www.semanticscholar.org/paper/A-String-Matching-Algorithm-Fast-on-the-Average-Commentz-Walter/aa953d077bcdecd6a879f8207bdd2180306b0c8d
    - https://cp-algorithms.com/string/aho_corasick.html
    - https://en.wikipedia.org/wiki/Aho%E2%80%93Corasick_algorithm
