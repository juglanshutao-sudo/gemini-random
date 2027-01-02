# Batch 13 (`20261230-g13s`) Verified References & Real-Demand Evidence

Verified on 2026-12-30 via live `google:search` across three independent Wave-1 research subagents.

## P01: `lasso-cd-vs-ista-vs-fista-vs-admm-sparse-lab--g13s--p01` (F, 探索研发)
- Tibshirani (1996), *Regression Shrinkage and Selection Via the Lasso*, JRSSB 58(1):267–288: https://academic.oup.com/jrsssb/article/58/1/267/7027929
- Beck & Teboulle (2009), *A Fast Iterative Shrinkage-Thresholding Algorithm for Linear Inverse Problems*, SIIMS: https://epubs.siam.org/doi/10.1137/080716542
- O'Donoghue & Candès (2012/2015), *Adaptive Restart for Accelerated Gradient Schemes*: https://arxiv.org/abs/1204.3982
- Boyd et al. (2011), *Distributed Optimization and Statistical Learning via ADMM*: https://web.stanford.edu/~boyd/papers/pdf/admm_distr_stats.pdf
- Friedman, Hastie & Tibshirani (2010), *Regularization Paths for Generalized Linear Models via Coordinate Descent* (`glmnet`): https://www.jstatsoft.org/v33/i01/
- `mathurinm/celer` Fast Lasso Solver: https://github.com/mathurinm/celer
- `scikit-learn` `Lasso` API Reference: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Lasso.html

## P02: `clustering-kmeanspp-vs-gmm-em-vs-dbscan-vs-spectral-lab--g13s--p02` (E, 探索研发)
- Arthur & Vassilvitskii (2007), *k-means++: The Advantages of Careful Seeding* (SODA): https://theory.stanford.edu/~sergei/papers/kMeansPP-soda.pdf
- Dempster, Laird & Rubin (1977), *Maximum Likelihood from Incomplete Data via the EM Algorithm*: https://academic.oup.com/jrsssb/article/39/1/1/7027539
- Ester, Kriegel, Sander & Xu (1996), *DBSCAN* (KDD-96): https://file.biolab.si/papers/1996-DBSCAN-KDD.pdf
- Ng, Jordan & Weiss (2001), *On Spectral Clustering: Analysis and an algorithm* (NIPS 14): https://papers.neurips.cc/paper/2092-on-spectral-clustering-analysis-and-an-algorithm.pdf
- von Luxburg (2007), *A Tutorial on Spectral Clustering*: https://arxiv.org/abs/0711.0189
- `scikit-learn` Clustering User Guide: https://scikit-learn.org/stable/modules/clustering.html

## P03: `mst-kruskal-vs-prim-vs-boruvka-graph-bench--g13s--p03` (G, 探索研发)
- Kruskal (1956), *On the Shortest Spanning Subtree of a Graph*: http://www.cs.yale.edu/homes/lans/readings/routing/kruskal-1956.pdf
- Prim (1957), *Shortest Connection Networks And Some Generalizations*: https://www.semanticscholar.org/paper/Shortest-connection-networks-and-some-Prim/db805efb78d46588b5b45f1fd6487ece13e59e38
- Nešetřil, Milková & Nešetřilová (2001), *Otakar Borůvka on Minimum Spanning Tree Problem*: https://www.cmat.edu.uy/~marclan/TAG/Sellanes/boruvka.pdf
- CP-Algorithms — Kruskal's Algorithm: https://cp-algorithms.com/graph/mst_kruskal.html
- CP-Algorithms — Prim's Algorithm: https://cp-algorithms.com/graph/mst_prim.html
- NetworkX `minimum_spanning_tree` Docs: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.tree.mst.minimum_spanning_tree.html
- Boost.Graph Kruskal MST Docs: https://www.boost.org/doc/libs/latest/libs/graph/doc/html/graph/algorithms/spanning_trees/kruskal_min_spanning_tree.html

## P04: `changepoint-cusum-vs-pelt-vs-binseg-bocpd-lab--g13s--p04` (E, 探索研发)
- Killick, Fearnhead & Eckley (2012), *Optimal detection of changepoints with a linear computational cost* (PELT): https://arxiv.org/abs/1101.1438
- Scott & Knott (1974), Binary Segmentation: https://www.semanticscholar.org/paper/A-Cluster-Analysis-Method-for-Grouping-Means-in-the-Scott-Knott/f9fedcffd7e254ccfd2ea340dffec92f0a0cb53f
- Adams & MacKay (2007), *Bayesian Online Changepoint Detection* (BOCPD): https://arxiv.org/abs/0710.3742
- Page (1954), *Continuous Inspection Schemes* (CUSUM): https://academic.oup.com/biomet/article-abstract/41/1-2/100/456627
- Truong, Oudre & Vayatis (2020), *Selective review of offline change point detection methods*: https://arxiv.org/abs/1801.00718
- `deepcharles/ruptures` Repository: https://github.com/deepcharles/ruptures
- `ruptures` Official Documentation: https://centre-borelli.github.io/ruptures-docs/

## P05: `postfix-main-cf-smtp-tls-security-auditor--g13s--p05` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/docker-mailserver/docker-mailserver/issues/4416 (2025-03-16: `mynetworks = 0.0.0.0/0` + `smtpd_relay_restrictions` open relay misconfiguration)
- https://github.com/docker-mailserver/docker-mailserver/issues/4058 (2024-06-09: `smtpd_relay_restrictions` and STARTTLS vs port 465/587)
- https://github.com/docker-mailserver/docker-mailserver/issues/3969 (2024-04-03: `SSL_TYPE=none` sets `smtp_tls_security_level` and `smtpd_tls_security_level` to `none`)
- https://github.com/docker-mailserver/docker-mailserver/issues/3926 (2024-03-04: TLS setup, STARTTLS vs implicit TLS, FQDN cert matching)
### Official References
- https://www.postfix.org/postconf.5.html
- https://www.postfix.org/SMTPD_ACCESS_README.html
- https://www.postfix.org/FORWARD_SECRECY_README.html

## P06: `squid-conf-proxy-ssrf-acl-security-auditor--g13s--p06` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/langgenius/dify/issues/25801 (2025-09-16: SSRF triggered by Squid `acl src_all src all` and `http_access allow src_all`)
- https://github.com/github/gh-aw/issues/78 (2025-08-13: Squid egress proxy `forwarded_for delete` and `via off`)
- https://github.com/langgenius/dify/issues/23264 (2025-07-31: Squid ACL misconfigurations around `Safe_ports` and `SSL_ports`)
- https://github.com/langgenius/dify/issues/19615 (2025-05-13: `squid.conf.template` comments out `deny !Safe_ports` / `CONNECT !SSL_ports`)
- https://github.com/opnsense/plugins/issues/3827 (2024-02-19: Production `squid.conf` `http_port 127.0.0.1` and `forwarded_for truncate`)
### Official References
- https://www.squid-cache.org/Doc/config/http_access/
- https://www.squid-cache.org/Doc/config/forwarded_for/
- https://www.squid-cache.org/Doc/config/http_port/
- https://www.squid-cache.org/Doc/config/access_log/

## P07: `clickhouse-config-xml-security-auditor--g13s--p07` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/ClickHouse/ClickHouse/issues/84208 (2025-07-22: `default` user credential requirements `password`, `password_sha256_hex`, `no_password`)
- https://github.com/ClickHouse/ClickHouse/issues/69836 (2024-09-20: `<listen_host>` set to `::` or `0.0.0.0` binding behavior)
- https://github.com/ClickHouse/ClickHouse/issues/56482 (2023-11-08: `access_management` default off vs enabled trade-offs)
- https://github.com/ClickHouse/ClickHouse/issues/54111 (2023-08-31: `password_sha256_hex` authentication for replication user)
### Official References
- https://clickhouse.com/docs/concepts/features/security/access-rights
- https://clickhouse.com/docs/concepts/features/security/tls/configuring-tls
- https://clickhouse.com/docs/concepts/features/configuration/settings/settings-users
- https://clickhouse.com/docs/concepts/features/configuration/server-config/configuration-files

## P08: `nginx-ingress-annotations-security-auditor--g13s--p08` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/kubernetes/ingress-nginx/issues/14008 (2025-10-03: CVE-2025-1974 mitigation & admission webhook nginx config validation)
- https://github.com/kubernetes/ingress-nginx/issues/13804 (2025-08-19: `ssl-redirect: false` / `force-ssl-redirect: "false"` behavior)
- https://github.com/kubernetes/ingress-nginx/issues/12648 (2025-01-09: `allowSnippetAnnotations: true` vs admission webhook rejecting `ServerSnippet`)
- https://github.com/kubernetes/ingress-nginx/issues/12625 (2025-01-05: `server-snippet` risk level `Critical` blocked by default since v1.12)
- https://github.com/kubernetes/ingress-nginx/issues/11990 (2024-09-18: `enable-cors: "true"`, `cors-allow-origin: '*'`, and `configuration-snippet`)
### Official References
- https://kubernetes.io/blog/2025/03/24/ingress-nginx-cve-2025-1974/
- https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/
- https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/configmap/
- https://kubernetes.github.io/ingress-nginx/user-guide/miscellaneous/

## P09: `memcached-flags-config-security-auditor--g13s--p09` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/memcached/memcached/issues/1384 (2026-12-23: UDP enabled `-U 11211` cross-client datagram leak/stall)
- https://github.com/memcached/memcached/issues/1181 (2024-10-21: TLS client connection support and mixed listeners `-l 0.0.0.0:11211 -l notls:127.0...`)
- https://github.com/bitnami/containers/issues/47418 (2023-09-05: Memcached TLS flags `ssl_verify_mode`, `ssl_ciphers`, `ssl_ca_cert`)
- https://github.com/bitnami/containers/issues/24488 (2023-02-18: SASL authentication issues with binary protocol)
### Official References
- https://github.com/memcached/memcached/wiki/ConfiguringServer
- https://github.com/memcached/memcached/wiki/SASLHowto
- https://github.com/memcached/memcached/wiki/ReleaseNotes1642

## P10: `wave-2d-fdtd-interference-diffraction-sandbox--g13s--p10` (A, 交互沙盒)
- Mur (1981) Absorbing Boundary Conditions: https://www.semanticscholar.org/paper/Absorbing-Boundary-Conditions-for-the-Approximation-Mur/008d140ab2aad3a95380207f47f2c8a08497f7a2
- Courant, Friedrichs, & Lewy (1967 [1928]) CFL Condition: https://web.stanford.edu/class/cme324/classics/courant-friedrichs-lewy.pdf
- Yee (1966) FDTD Paper: https://home.cc.umanitoba.ca/~lovetrij/cECE7810/Papers/Yee%201966%20HiRes.pdf
- `nagataniyoshiki/FDTD_processing`: https://github.com/nagataniyoshiki/FDTD_processing
- `barntsen/PyAc2d`: https://github.com/barntsen/PyAc2d

## P11: `hitori-constraint-connectivity-solver-studio--g13s--p11` (A, 交互解谜)
- Nikoli Official Hitori Rules: https://www.nikoli.co.jp/en/puzzles/hitori/
- Solving and Generating Hitori and Binairo Puzzles (arXiv): https://arxiv.org/html/2608.00768v1
- Van der Knijff (2021), *Solving and Generating Puzzles with a Connectivity Constraint*: https://www.cs.ru.nl/bachelors-theses/2021/Gerhard_van_der_Knijff___1006946___Solving_and_generating_puzzles_with_a_connectivity_constraint.pdf
- `RonMidthun/hitori.py`: https://github.com/RonMidthun/hitori.py
- `johnmorrisdotca/kazu`: https://github.com/johnmorrisdotca/kazu

## P12: `harmonograph-damped-lissajous-pendulum-loom--g13s--p12` (B, 视觉艺术)
- UCSC Physics Demonstration Room — Harmonograph: https://ucscphysicsdemo.sites.ucsc.edu/harmonograph/
- Further Understanding for Lissajous Figures (AIP): https://pubs.aip.org/aapt/pte/article/59/1/62/1017144/Further-Understanding-for-Lissajous-Figures
- Elias Little (2019), *Lissajous Curves*: https://eliasl.com/Papers/Lissajous%20Curves.pdf
- `alex-page/harmonograph.art`: https://github.com/alex-page/harmonograph.art
- `jamshedhossan9/harmonograph`: https://github.com/jamshedhossan9/harmonograph

## P13: `convex-hull-graham-andrew-quickhull-studio--g13s--p13` (D, 创作工具)
- Andrew (1979) Monotone Chain: https://www.semanticscholar.org/paper/Another-Efficient-Algorithm-for-Convex-Hulls-in-Two-Andrew/5515264e5978cc685ddc4e8e88df56901a396c66
- Barber, Dobkin, & Huhdanpaa (1996) Quickhull: https://www.cise.ufl.edu/~ungor/courses/fall06/papers/QuickHull.pdf
- Toussaint (1983) Rotating Calipers: https://web.cs.swarthmore.edu/~adanner/cs97/s08/pdf/calipers.pdf
- CP-Algorithms Convex Hull: https://cp-algorithms.com/geometry/convex-hull.html
- CGAL 2D Convex Hulls: https://doc.cgal.org/Manual/3.1/doc_html/cgal_manual/Convex_hull_2/Chapter_main.html

## P14: `decision-tree-cart-vs-random-forest-oob-sim--g13s--p14` (E, AI 系统)
- Breiman (2001), *Random Forests*: https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf
- `scikit-learn` Ensemble Methods Guide: https://scikit-learn.org/stable/modules/ensemble.html
- `scikit-learn` `RandomForestClassifier` API: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html
- `scikit-learn` `permutation_importance` API: https://scikit-learn.org/stable/modules/generated/sklearn.inspection.permutation_importance.html

## P15: `skip-graph-vs-treap-vs-avl-ordered-set-sim--g13s--p15` (G, 基础系统)
- MIT 6.006 AVL Tree Recitation Notes (Adelson-Velsky & Landis 1962): https://courses.csail.mit.edu/6.006/fall09/recitations/recitation04.pdf
- Seidel & Aragon (1996), *Randomized Search Trees* (Treap): https://faculty.washington.edu/aragon/pubs/rst96.pdf
- Pugh (1990), *Skip Lists*: https://homepage.divms.uiowa.edu/~ghosh/skip.pdf
- CP-Algorithms — Treap: https://cp-algorithms.com/data_structures/treap.html

## P16: `sha256-hmac-hkdf-rfc5869-crypto-primitive-sim--g13s--p16` (G, 基础系统)
- NIST FIPS 180-4 (SHS) Official PDF: https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.180-4.pdf
- IETF RFC 2104 (HMAC): https://www.rfc-editor.org/info/rfc2104/
- IETF RFC 5869 (HKDF): https://www.rfc-editor.org/info/rfc5869/
- NIST CAVP Secure Hashing: https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program/secure-hashing
- PyCryptodome KDF (HKDF) Docs: https://pycryptodome.readthedocs.io/en/v3.21.0/src/protocol/kdf.html
