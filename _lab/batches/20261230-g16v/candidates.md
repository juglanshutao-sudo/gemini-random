# Batch 20261230-g16v 选题与参照研究（V0–V1）

- **批次号**: `20261230-g16v`
- **开发分支**: `batch/20261230-g16v`
- **零重复核对**: 已对照 `_lab/catalog/index.json` 既有 240 项历史作品，16 项选题全部零重复。
- **配额规划**: 16 项总计（探索研发 4 项 `P01`–`P04`；真实需求 5 项 `P05`–`P09`；交互/视觉/AI/系统 7 项 `P10`–`P16`）。

## 探索研发组（P01–P04）

### P01 `pde-heat-ftcs-vs-btcs-vs-crank-nicolson-vs-spectral-lab--g16v--p01` (F)
- **核心问题**: 对比 1D 热传导方程在光滑正弦初始条件与不连续方波初始条件下，显式 FTCS、隐式 BTCS、Crank-Nicolson 与 Fourier 谱方法在 CFL 稳定性、高波数数值耗散/伪振荡（Gibbs/Crank-Nicolson 振荡）及高精度收敛效率上的权衡。
- **真实参照**:
  1. Crank & Nicolson (1947): https://www.cambridge.org/core/journals/mathematical-proceedings-of-the-cambridge-philosophical-society/article/practical-method-for-numerical-evaluation-of-solutions-of-partial-differential-equations-of-the-heatconduction-type/B3230893A53384D418228AB39D41A451
  2. MIT 18.336 Numerical Methods for PDEs: https://math.mit.edu/classes/18.336/index.html
  3. SciPy `solve_banded`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve_banded.html
  4. SciPy `scipy.fft`: https://docs.scipy.org/doc/scipy/reference/fft.html
  5. NumPy `numpy.fft`: https://numpy.org/doc/2.1/reference/routines.fft.html

### P02 `feature-selection-mi-vs-lasso-vs-rfe-vs-perm-lab--g16v--p02` (E)
- **核心问题**: 在线性高相关、纯非线性交互与强共线性冗余三种合成数据机制下，系统评估 Mutual Information、Lasso L1、RFE 与 Permutation Importance 的真特征召回率（Support Recovery F1）、下游模型泛化误差与单线程计算耗时。
- **真实参照**:
  1. Tibshirani (1996) Lasso: https://academic.oup.com/jrsssb/article/58/1/267/7027929
  2. Guyon et al. (2002) SVM-RFE: https://web.njit.edu/~usman/courses/cs732_spring15/GENESEL.PDF
  3. scikit-learn `mutual_info_regression`: https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.mutual_info_regression.html
  4. scikit-learn `RFE`: https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.RFE.html
  5. scikit-learn `permutation_importance`: https://scikit-learn.org/stable/modules/generated/sklearn.inspection.permutation_importance.html

### P03 `bipartite-matching-hopcroft-karp-vs-kuhn-vs-hungarian-bench--g16v--p03` (G)
- **核心问题**: 基准评测无权二分图最大匹配（Hopcroft-Karp vs Kuhn 增广路）在稀疏随机图、稠密图与长增广路径退化图上的复杂度扩展，并对比带权指派问题中 Kuhn-Munkres (Hungarian) 算法与 `scipy.optimize.linear_sum_assignment` 的数值一致性和吞吐性能。
- **真实参照**:
  1. Hopcroft & Karp (1973) SIAM: https://epubs.siam.org/doi/10.1137/0202019
  2. Kuhn (1955) Hungarian Method: https://web.eecs.umich.edu/~pettie/matching/Kuhn-hungarian-assignment.pdf
  3. CP-Algorithms Hungarian: https://cp-algorithms.com/graph/hungarian-algorithm.html
  4. NetworkX `hopcroft_karp_matching`: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.bipartite.matching.hopcroft_karp_matching.html
  5. SciPy `linear_sum_assignment`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html

### P04 `robust-reg-ols-vs-huber-vs-ransac-vs-theilsen-lab--g16v--p04` (E)
- **核心问题**: 在纯垂直离群值（Y-outliers）与高杠杆点（X-leverage outliers）两类污染模式下，量化对比 OLS、Huber IRLS、RANSAC 与 Theil-Sen 在 0%–40% 污染率下的崩溃点（breakdown point）、斜率估计偏差与计算耗时。
- **真实参照**:
  1. Huber (1964) Project Euclid: https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-35/issue-1/Robust-Estimation-of-a-Location-Parameter/10.1214/aoms/1177703732.full
  2. Fischler & Bolles (1981) RANSAC: https://www.cs.ait.ac.th/~mdailey/cvreadings/Fischler-RANSAC.pdf
  3. Sen (1968) Theil-Sen JASA: https://www.tandfonline.com/doi/abs/10.1080/01621459.1968.10480934
  4. scikit-learn `HuberRegressor`: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.HuberRegressor.html
  5. scikit-learn `RANSACRegressor`: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.RANSACRegressor.html
  6. scikit-learn `TheilSenRegressor`: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.TheilSenRegressor.html

## 真实需求实用软件组（P05–P09）

### P05 `consul-hcl-json-acl-tls-security-auditor--g16v--p05` (C, 真实需求)
- **需求证据**:
  - GHSA-3x54-387h-9662 (CVE-2026-135265, RPC ACL bypass): https://github.com/advisories/GHSA-3x54-387h-9662
  - GHSA-27m6-255m-6q58 (CVE-2026-19113, unauth HTTP API DoS): https://github.com/advisories/GHSA-27m6-255m-6q58
  - GHSA-924q-7grr-82mf (CVE-2026-105626, HTTP API memory exhaustion): https://github.com/advisories/GHSA-924q-7grr-82mf
  - hashicorp/consul#21929 (ACL join bypass): https://github.com/hashicorp/consul/issues/21929
  - hashicorp/consul#22234 (ACL default_policy deny + auto_encrypt): https://github.com/hashicorp/consul/issues/22234
- **官方参照**:
  - https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/encryption
  - https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/tls
  - https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/general
  - https://developer.hashicorp.com/consul/docs/reference/agent/configuration-file/acl

### P06 `varnish-vcl-cache-poisoning-acl-security-auditor--g16v--p06` (C, 真实需求)
- **需求证据**:
  - GHSA-m9gq-cmcj-p62x (CVE-2026-34475, cache poisoning/auth bypass): https://github.com/advisories/ghsa-m9gq-cmcj-p62x
  - GHSA-26pg-g54q-jv62 (CVE-2026-40394, workspace overflow DoS): https://github.com/advisories/GHSA-26pg-g54q-jv62
  - GHSA-ccgv-pvfh-c426 (CVE-2025-30347, OOB read): https://github.com/advisories/GHSA-ccgv-pvfh-c426
  - GHSA-c3wj-m54r-wfgq (CVE-2024-30156, HTTP/2 DoS): https://github.com/advisories/GHSA-c3wj-m54r-wfgq
  - varnishcache/varnish-cache#3963 (invalid SNI/Host headers): https://github.com/varnishcache/varnish-cache/issues/3963
- **官方参照**:
  - https://varnish-cache.org/docs/trunk/users-guide/purging.html
  - https://varnish-cache.org/docs/7.0/users-guide/vcl-built-in-subs.html
  - https://varnish-cache.org/docs/8.0/users-guide/
  - https://vinyl-cache.org/docs/trunk/users-guide/vcl-example-acls.html

### P07 `lighttpd-conf-tls-cgi-header-security-auditor--g16v--p07` (C, 真实需求)
- **需求证据**:
  - GHSA-q6m4-mc63-6534 (CVE-2026-152877, mod_webdav infinite loop): https://github.com/advisories/GHSA-q6m4-mc63-6534
  - GHSA-fvx8-q97q-cw73 (CVE-2025-12642, HTTP trailer smuggling): https://github.com/advisories/GHSA-fvx8-q97q-cw73
  - GHSA-23jw-jg3f-6352 (CVE-2026-22903, SESSIONID stack overflow): https://github.com/advisories/GHSA-23jw-jg3f-6352
  - GHSA-qfjw-8qqh-5c6x (CVE-2026-18754, static RSA key in Lighttpd TLS): https://github.com/advisories/GHSA-qfjw-8qqh-5c6x
- **官方参照**:
  - https://redmine.lighttpd.net/projects/lighttpd/wiki/Docs_ConfigurationOptions
  - https://redmine.lighttpd.net/projects/lighttpd/wiki/mod_cgi
  - https://redmine.lighttpd.net/projects/lighttpd/wiki/Mod_fastcgi
  - https://redmine.lighttpd.net/projects/lighttpd/wiki/Release-1_4_68

### P08 `chrony-conf-ntp-nts-amplification-security-auditor--g16v--p08` (C, 真实需求)
- **需求证据**:
  - GHSA-86x8-8236-jh9x (CVE-2026-150234, chrony.conf CRLF directive injection): https://github.com/advisories/GHSA-86x8-8236-jh9x
  - bottlerocket-os/bottlerocket#4473 (chrony.conf allow/cmdallow/bindcmdaddress): https://github.com/bottlerocket-os/bottlerocket/issues/4473
  - GHSA-73h7-c2xm-9mrv (CVE-2020-14367, chrony PID symlink): https://github.com/advisories/GHSA-73h7-c2xm-9mrv
- **官方参照**:
  - https://chrony-project.org/doc/4.6.1/chrony.conf.html
  - https://chrony-project.org/doc/4.6/chronyc.html
  - https://chrony-project.org/doc/4.4/chronyc.html
  - https://chrony-project.org/faq.html
  - https://chrony-project.org/doc/spec/nts-compliant-128gcm.html

### P09 `suricata-yaml-ids-ips-capture-security-auditor--g16v--p09` (C, 真实需求)
- **需求证据**:
  - GHSA-6v4p-4w5x-9fp2 (CVE-2026-63347, suricata-update path traversal & run-as non-root): https://github.com/advisories/GHSA-6v4p-4w5x-9fp2
  - GHSA-4jpj-5857-48jp (CVE-2026-94084, HTTP/2 UAF): https://github.com/advisories/GHSA-4jpj-5857-48jp
  - GHSA-4wwf-734g-mqm8 (CVE-2026-94083, DoH2 parser type confusion): https://github.com/advisories/ghsa-4wwf-734g-mqm8
  - GHSA-j33g-47h2-2687 (CVE-2026-59674, symlink root escalation): https://github.com/advisories/GHSA-j33g-47h2-2687
  - GHSA-7x36-v2p9-4w5j (CVE-2025-12490, pfSense Suricata path traversal): https://github.com/advisories/GHSA-7x36-v2p9-4w5j
- **官方参照**:
  - https://docs.suricata.io/en/latest/configuration/suricata-yaml.html
  - https://docs.suricata.io/en/latest/security.html
  - https://docs.suricata.io/en/suricata-7.0.14/upgrade.html
  - https://docs.suricata.io/en/latest/output/eve/eve-json-output.html

## 交互/视觉/AI/系统组（P10–P16）

### P10 `acoustics-doppler-mach-cone-ripple-sandbox--g16v--p10` (A)
- **参照**: https://openstax.org/books/university-physics-volume-1/pages/17-7-the-doppler-effect , https://openstax.org/books/university-physics-volume-1/pages/17-8-shock-waves , https://github.com/kousen/shockwaves , https://physicsdaily.github.io/simulations/doppler-effect-beats/

### P11 `futoshiki-inequality-latin-csp-solver-studio--g16v--p11` (A)
- **参照**: https://www.cs.ubc.ca/~mack/Publications/b2hd-AI77.html , https://www.semanticscholar.org/paper/Consistency-in-Networks-of-Relations-Mackworth/70f3161f62a4a43580eb47d2157e98e880738594 , https://people.engr.tamu.edu/andreas-klappenecker/csce411-s17/csce411-platin-squares.pdf , https://github.com/bissessk/Futoshiki-Solver-using-Backtracking-and-Forward-Checking

### P12 `ifs-barnsley-sierpinski-heighway-chaos-loom--g16v--p12` (B)
- **参照**: https://maths-people.anu.edu.au/~john/Assets/Research%20Papers/fractals_self-similarity.pdf , https://mate.dm.uba.ar/~umolter/materias/referencias/B.pdf , https://en.wikipedia.org/wiki/Barnsley_fern , https://en.wikipedia.org/wiki/Dragon_curve , https://en.wikipedia.org/wiki/Box_counting

### P13 `bspline-deboor-knot-vector-curve-studio--g16v--p13` (D)
- **参照**: https://www.semanticscholar.org/paper/4c922be8a3e4384eb6ed3bbe061df00759dfe4d2 , https://archive.org/details/practicalguideto0027debo , https://cse.usf.edu/~lespiegl/nurbs.htm , https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/B-spline/bspline-curve-prop.html

### P14 `knn-kdtree-vs-balltree-vs-bruteforce-sim--g16v--p14` (E)
- **参照**: https://www.semanticscholar.org/paper/Multidimensional-binary-search-trees-used-for-Bentley/cc73bacd6a00442570d15e122604ad6862b8663d , https://steveomohundro.com/wp-content/uploads/2009/03/omohundro89_five_balltree_construction_algorithms.pdf , https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.NearestNeighbors.html , https://scikit-learn.org/stable/modules/neighbors.html

### P15 `suffix-array-lcp-kasai-pattern-sim--g16v--p15` (G)
- **参照**: https://epubs.siam.org/doi/10.1137/0222058 , https://www.semanticscholar.org/paper/Linear-Time-Longest-Common-Prefix-Computation-in-Kasai-Lee/f5e5f365acc6f00c014c523c65efd9df6cee2606 , https://cp-algorithms.com/string/suffix-array.html

### P16 `splay-tree-amortized-self-adjusting-sim--g16v--p16` (G)
- **参照**: https://www.cs.princeton.edu/courses/archive/fall03/cs528/handouts/self%20binary.pdf , https://www.semanticscholar.org/paper/Self-adjusting-binary-search-trees-Sleator-Tarjan/bb3c073053d93d6abfef9a9c76ec2c5d7f09c313 , https://en.wikipedia.org/wiki/Splay_tree , https://opendsa-server.cs.vt.edu/ODSA/Books/duke/cs201/spring-2025/MW/html/Splay.html
