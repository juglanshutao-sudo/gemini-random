# Batch `20261230-g17w` — 选题立项、参照调研与需求证据总表

- 批次号：`20261230-g17w`（第 17 批次，总作品数 `256 -> 272`）
- 配额核验：16 项全新作品（探索研发 `4` 项 `P01–P04`；公开可核验真实需求实用工具 `5` 项 `P05–P09`；原创交互/视觉/AI/系统体验 `7` 项 `P10–P16`），与历史 256 项零重复。

## P01–P04 探索研发项目（每项 ≥3 权威参照）

1. **P01 `eigensolver-power-vs-qr-vs-lanczos-vs-arnoldi-lab--g17w--p01`** (F, 探索研发)
   - 参照 1：Lanczos (1950), *An Iteration Method for the Solution of the Eigenvalue Problem* — https://nvlpubs.nist.gov/nistpubs/jres/045/jresv45n4p255_a1b.pdf
   - 参照 2：Francis (1961), *The QR Transformation* — https://academic.oup.com/comjnl/article-abstract/4/3/265/380632
   - 参照 3：Golub & Van Loan (2013), *Matrix Computations* — https://www.press.jhu.edu/books/title/10678/matrix-computations
   - 参照 4：Trefethen & Bau (2022), *Numerical Linear Algebra* — https://epubs.siam.org/doi/book/10.1137/1.9781611977165
   - 参照 5：SciPy `scipy.linalg.eigh` — https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.eigh.html
   - 差距分析：教科书与库文档很少在同一对称谱（孤立大谱隙 vs 紧簇小谱隙）下并列量化无重正交 Lanczos 的鬼特征值/正交性损失、全重正交 Lanczos、Householder+Wilkinson-Shift QR 与 Power Deflation 的残差与吞吐差异。

2. **P02 `timeseries-ar-vs-holt-winters-vs-kalman-local-level-lab--g17w--p02`** (E, 探索研发)
   - 参照 1：Winters (1960), *Forecasting Sales by Exponentially Weighted Moving Averages* — https://pubsonline.informs.org/doi/10.1287/mnsc.6.3.324
   - 参照 2：Hyndman & Athanasopoulos (FPP3) — https://otexts.com/fpp3/
   - 参照 3：Durbin & Koopman (2012), *Time Series Analysis by State Space Methods* — https://academic.oup.com/book/16563
   - 参照 4：statsmodels `ExponentialSmoothing.fit` — https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.exponential_smoothing.ExponentialSmoothing.fit.html
   - 参照 5：statsmodels `UnobservedComponents` — https://www.statsmodels.org/devel/generated/statsmodels.tsa.statespace.structural.UnobservedComponents.html
   - 差距分析：在严格零泄漏滚动多步预测窗口下，将 AR(12) OLS、加性 Holt-Winters、局部线性趋势 Kalman 状态空间与 Seasonal Naive 跨强季节/趋势转折/高噪机制做同台对照。

3. **P03 `toposort-kahn-vs-dfs-vs-critical-path-dag-bench--g17w--p03`** (G, 探索研发)
   - 参照 1：Kahn (1962), *Topological sorting of large networks* — https://www.semanticscholar.org/paper/Topological-sorting-of-large-networks-Kahn/7724172425879e96bd4deee1c175ba840ebac5a6
   - 参照 2：Kelley & Walker (1959), *Critical-Path Planning and Scheduling* — https://mosaicprojects.com.au/PDF/PM-History_Critical_Path_Planning_&_Scheduling_Kelley_and_Walker_1959.pdf
   - 参照 3：CP-Algorithms *Topological Sorting* — https://cp-algorithms.com/graph/topological-sort.html
   - 参照 4：NetworkX `topological_sort` — https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.dag.topological_sort.html
   - 参照 5：NetworkX `dag_longest_path` — https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.dag.dag_longest_path.html
   - 差距分析：量化稀疏随机 DAG、分层神经网络 DAG 与深度菱形链 DAG 上 Kahn 入度队列、迭代三色 DFS 与 PERT/CPM 关键路径松弛度计算的吞吐与边访问局部性。

4. **P04 `active-learning-uncertainty-vs-qbc-vs-coreset-lab--g17w--p04`** (E, 探索研发)
   - 参照 1：Settles (2009), *Active Learning Literature Survey* — https://burrsettles.com/pub/settles.activelearning.pdf
   - 参照 2：Seung, Opper & Sompolinsky (1992), *Query by Committee* — https://www.researchgate.net/publication/221497539_Query_by_Committee
   - 参照 3：Sener & Savarese (2018), *Core-Set Approach* — https://arxiv.org/abs/1708.00489
   - 参照 4：scikit-activeml API — https://scikit-activeml.github.io/latest/generated/api/skactiveml.html
   - 参照 5：modAL Docs — https://modal-python.readthedocs.io/en/latest/
   - 差距分析：在固定随机种子池与共享 RBF-Logistic 基学习器下，对比 Random、Margin Uncertainty、Bagged QBC 与 Greedy k-Center Coreset 在异构非线性边界与不平衡池上的标注效率与冷启动方差。

## P05–P09 公开可核验真实需求实用工具（每项 ≥3 需求证据 + ≥3 官方文档）

5. **P05 `keepalived-conf-vrrp-auth-script-security-auditor--g17w--p05`** (C, 真实需求)
   - 需求证据：
     - https://github.com/acassen/keepalived/issues/2617 (2025-05-16 `enable_script_security` + `script_user` config test crash)
     - https://github.com/acassen/keepalived/issues/2689 (2026-02-24 `script_user` supplementary group drop)
     - https://github.com/acassen/keepalived/issues/2634 (2025-07-01 parser heap-use-after-free)
   - 官方参照：
     - https://www.keepalived.org/documentation/keepalived-conf/
     - https://www.keepalived.org/documentation/user-guide/configuration-synopsis/
     - https://github.com/acassen/keepalived/blob/master/doc/man/man5/keepalived.conf.5.in

6. **P06 `pgbouncer-ini-tls-auth-pool-security-auditor--g17w--p06`** (C, 真实需求)
   - 需求证据：
     - https://github.com/advisories/GHSA-vjv5-3g46-r9cv (2026-12-17 CVE-2026-145687 UAF/crash)
     - https://github.com/advisories/GHSA-r44x-6j2h-47jr (2026-12-17 CVE-2026-145679 `auth_type = hba`)
     - https://github.com/advisories/GHSA-6mw5-fh9r-7pgv (2026-12 CVE-2026-145686 SCRAM DoS)
     - https://access.redhat.com/security/cve/cve-2026-6668 (2026-09-23 packet buffer DoS)
     - https://github.com/pgbouncer/pgbouncer/issues/1186 (2024-10-17 `scram-sha-256` plaintext friction)
   - 官方参照：
     - https://www.pgbouncer.org/config.html
     - https://github.com/pgbouncer/pgbouncer/blob/master/SECURITY.md
     - https://github.com/pgbouncer/pgbouncer/blob/master/doc/security-self-assessment.md

7. **P07 `fluentbit-conf-tls-parser-buffer-security-auditor--g17w--p07`** (C, 真实需求)
   - 需求证据：
     - https://nvd.nist.gov/vuln/detail/cve-2024-4323 (2024-05-20 Linguistic Lumberjack CVSS 9.8)
     - https://github.com/advisories/GHSA-68mr-468g-4wmg (2024-05-20 GHSA for CVE-2024-4323)
     - https://github.com/advisories/GHSA-2949-r76x-4vc4 (2025-11-24 CVE-2025-12969 `in_forward` auth bypass)
     - https://github.com/advisories/GHSA-mjmc-4hm9-g39m (2025-11-24 CVE-2025-12972 `out_file` path traversal)
   - 官方参照：
     - https://docs.fluentbit.io/manual/administration/monitoring
     - https://docs.fluentbit.io/manual/administration/transport-security
     - https://docs.fluentbit.io/manual/administration/backpressure

8. **P08 `vector-toml-observability-tls-sink-security-auditor--g17w--p08`** (C, 真实需求)
   - 需求证据：
     - https://github.com/vectordotdev/vector/security/advisories/GHSA-rrfg-9487-mhp6 (2026-07-14 CVE-2026-77619 logstash DoS)
     - https://nvd.nist.gov/vuln/detail/CVE-2026-77621 (2026-09-22 file sink templated path traversal)
     - https://osv.dev/vulnerability/CVE-2026-77620 (2026-09-22 nested compressed frames DoS)
     - https://github.com/vectordotdev/vector/issues/20152 (2024-03-22 `verify_certificate` confusion)
   - 官方参照：
     - https://vector.dev/docs/reference/configuration/api/
     - https://vector.dev/docs/reference/configuration/tls/
     - https://vector.dev/docs/reference/configuration/secrets/

9. **P09 `openldap-slapd-tls-acl-security-auditor--g17w--p09`** (C, 真实需求)
   - 需求证据：
     - https://github.com/advisories/GHSA-26fx-c7cw-5jh4 (2023-05-30 CVE-2023-2953 null deref)
     - https://github.com/advisories/GHSA-gcc9-wqf3-69qj (2026-01-07 CVE-2026-22185 LMDB heap-buffer-underflow)
     - https://github.com/advisories/GHSA-2r4p-jpmg-48f4 (2026-05-05 CVE-2026-44551 empty-password simple bind bypass)
   - 官方参照：
     - https://www.openldap.org/doc/admin26/security.html
     - https://www.openldap.org/doc/admin26/tls.html
     - https://www.openldap.org/doc/admin26/access-control.html

## P10–P16 原创交互/视觉/AI/系统体验项目（每项 ≥3 权威参照）

10. **P10 `coupled-oscillators-normal-modes-wave-sandbox--g17w--p10`** (A, 原创体验)
    - https://openstax.org/books/university-physics-volume-1/pages/16-6-standing-waves-and-resonance
    - https://ocw.mit.edu/courses/8-03sc-physics-iii-vibrations-and-waves-fall-2016/pages/part-i-mechanical-vibrations-and-waves/lecture-4/
    - https://en.wikipedia.org/wiki/Normal_mode
11. **P11 `kenken-calcudoku-cage-csp-solver-studio--g17w--p11`** (A, 原创体验)
    - https://en.wikipedia.org/wiki/KenKen
    - https://arxiv.org/pdf/1606.01045
    - https://en.wikipedia.org/wiki/AC-3_algorithm
12. **P12 `flowfield-perlin-curl-noise-ribbon-loom--g17w--p12`** (B, 原创体验)
    - https://www.cs.ubc.ca/~rbridson/docs/bridson-siggraph2007-curlnoise.pdf
    - https://people.csail.mit.edu/ericchan/bib/pdf/p681-perlin.pdf
    - https://cs.nyu.edu/~perlin/noise/
13. **P13 `catmull-rom-centripetal-arclength-curve-studio--g17w--p13`** (D, 原创体验)
    - https://www.semanticscholar.org/paper/A-CLASS-OF-LOCAL-INTERPOLATING-SPLINES-Catmull-Rom/804c8a9a657a0b0cba2e90a6a0c5c802f91cec49
    - https://people.engr.tamu.edu/schaefer/research/cr_cad.pdf
    - https://en.wikipedia.org/wiki/Centripetal_Catmull%E2%80%93Rom_spline
14. **P14 `crf-linear-chain-viterbi-logpartition-sim--g17w--p14`** (E, 原创体验)
    - https://www.cs.columbia.edu/~jebara/6772/papers/crf.pdf
    - https://arxiv.org/abs/1011.4088
    - https://sklearn-crfsuite.readthedocs.io/
15. **P15 `interval-tree-sweep-line-overlap-sim--g17w--p15`** (G, 原创体验)
    - https://en.wikipedia.org/wiki/Interval_tree
    - https://en.wikipedia.org/wiki/Sweep_line_algorithm
    - https://ocw.mit.edu/courses/6-046j-introduction-to-algorithms-sma-5503-fall-2005/resources/lecture-11-augmenting-data-structures-dynamic-order-statistics-interval-trees/
16. **P16 `roaring-bitmap-vs-wah-compressed-bitset-sim--g17w--p16`** (G, 原创体验)
    - https://arxiv.org/abs/1402.6407
    - https://arxiv.org/abs/1603.06549
    - https://sdm.lbl.gov/~kewu/ps/LBNL-49626-tods.pdf
    - https://roaringbitmap.org/
