# Batch 15 (`20261230-g15u`) Verified References & Real-Demand Evidence

Verified on 2026-12-30 via live `google:search` across three independent Wave-1 research subagents.

## P01: `interp-lagrange-vs-chebyshev-vs-cubic-spline-vs-barycentric-lab--g15u--p01` (F, 探索研发)
- Berrut & Trefethen (2004), *Barycentric Lagrange Interpolation* (SIAM Review): https://epubs.siam.org/doi/10.1137/S0036144502417715
- Berrut & Trefethen (2004) Author PDF (Oxford): https://people.maths.ox.ac.uk/trefethen/barycentric.pdf
- Fritsch & Carlson (1980), *Monotone Piecewise Cubic Interpolation* (SIAM J. Numer. Anal.): https://epubs.siam.org/doi/10.1137/0717021
- SciPy `CubicSpline` Manual: https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.CubicSpline.html
- SciPy `PchipInterpolator` Manual: https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html
- SciPy `BarycentricInterpolator` Manual: https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.BarycentricInterpolator.html

## P02: `boosting-adaboost-vs-gbd-vs-histogram-gbdt-lab--g15u--p02` (E, 探索研发)
- Freund & Schapire (1997), *A Decision-Theoretic Generalization of On-Line Learning* (AdaBoost PDF): https://www.cis.upenn.edu/~mkearns/teaching/COLT/adaboost.pdf
- Friedman (2001), *Greedy Function Approximation: A Gradient Boosting Machine*: https://projecteuclid.org/journals/annals-of-statistics/volume-29/issue-5/Greedy-function-approximation-A-gradient-boosting-machine/10.1214/aos/1013203451.short
- Ke et al. (2017), *LightGBM: A Highly Efficient Gradient Boosting Decision Tree* (NeurIPS PDF): https://proceedings.neurips.cc/paper/6907-lightgbm-a-highly-efficient-gradient-boosting-decision-tree.pdf
- scikit-learn `HistGradientBoostingClassifier` Docs: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html
- scikit-learn `GradientBoostingClassifier` Docs: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingClassifier.html

## P03: `scc-tarjan-vs-kosaraju-vs-pathbased-graph-bench--g15u--p03` (G, 探索研发)
- Tarjan (1972), *Depth-First Search and Linear Graph Algorithms* (SIAM J. Comput.): https://epubs.siam.org/doi/10.1137/0201010
- Gabow (2000), *Path-Based Depth-First Search for Strong and Biconnected Components* (PDF): https://www.cs.princeton.edu/courses/archive/spr03/cs423/download/path_based_dfs.pdf
- CP-Algorithms — Strongly Connected Components: https://cp-algorithms.com/graph/strongly-connected-components.html
- NetworkX `strongly_connected_components` Docs: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.components.strongly_connected_components.html
- NetworkX `kosaraju_strongly_connected_components` Docs: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.components.kosaraju_strongly_connected_components.html

## P04: `imbalance-smote-vs-classweight-vs-focal-vs-threshold-lab--g15u--p04` (E, 探索研发)
- Chawla et al. (2002), *SMOTE: Synthetic Minority Over-sampling Technique* (JAIR): https://www.jair.org/index.php/jair/article/view/10302
- Chawla et al. (2002) arXiv: https://arxiv.org/abs/1106.1813
- Lin et al. (2017), *Focal Loss for Dense Object Detection* (arXiv): https://arxiv.org/abs/1708.02002
- Lin et al. (2017) ICCV PDF: https://openaccess.thecvf.com/content_ICCV_2017/papers/Lin_Focal_Loss_for_ICCV_2017_paper.pdf
- imbalanced-learn `SMOTE` Docs: https://imbalanced-learn.org/stable/references/generated/imblearn.over_sampling.SMOTE.html
- scikit-learn Probability Calibration Guide: https://scikit-learn.org/stable/modules/calibration.html
- scikit-learn `TunedThresholdClassifierCV` Docs: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TunedThresholdClassifierCV.html

## P05: `dovecot-conf-imap-tls-auth-security-auditor--g15u--p05` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues & Advisories
- https://github.com/advisories/GHSA-7923-h3mf-4442 (2026-03-27 / CVE-2026-27855: Dovecot OTP auth replay attack)
- https://github.com/advisories/GHSA-fx6f-5qgf-9fmx (2026-03-27 / CVE-2026-24031: Dovecot SQL auth bypass via empty `auth_username_chars`)
- https://github.com/advisories/GHSA-3322-wpc2-p4m7 (2026-03-27 / CVE-2026-27860: Dovecot LDAP filter injection)
- https://github.com/dovecot/docker/issues/19 (2025-03-06: Dovecot 2.4.0 config TLS/cipher settings `ssl=yes`, `ssl_min_protocol`, `ssl_cipher_list`)
- https://github.com/advisories/GHSA-fx63-vgj4-88r8 (2024-09-06 / CVE-2024-25584: Dovecot `LF DOT LF` DATA smuggling)
### Official References
- https://doc.dovecot.org/main/core/config/ssl.html
- https://doc.dovecot.org/main/core/config/auth/overview.html
- https://doc.dovecot.org/2.3/settings/core/

## P06: `unbound-conf-dnssec-resolver-security-auditor--g15u--p06` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues & Advisories
- https://github.com/advisories/ghsa-r7j4-9v27-x32x (2026-10-21 / CVE-2026-96405: Unbound inbound decompression CPU exhaustion via recursive query access)
- https://github.com/advisories/ghsa-8wrv-pfvg-j383 (2026-09-16 / CVE-2026-80225: Unbound TCP/DoT event loop monopolization)
- https://github.com/advisories/GHSA-6w73-x38p-26g5 (2025-10-22 / CVE-2025-11411: Unbound promiscuous NS RRSets domain hijack)
- https://github.com/advisories/GHSA-g7cv-x9wx-38gx (2024-10-03 / CVE-2024-8508: Unbound name compression DoS)
- https://github.com/NLnetLabs/unbound/issues/994 (2024-01-16: DNSSEC & `unbound-control` config interaction)
### Official References
- https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound.conf.html
- https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound-control.html
- https://unbound.docs.nlnetlabs.nl/en/latest/getting-started/configuration.html
- https://unbound.docs.nlnetlabs.nl/en/latest/use-cases/home-resolver.html

## P07: `bind-named-conf-dns-security-auditor--g15u--p07` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues & Advisories
- https://github.com/advisories/GHSA-qhh7-j7w3-xfxq (2026-07-22 / CVE-2026-11605: BIND 9 superfluous RRSIG validation CPU exhaustion)
- https://github.com/advisories/GHSA-84m6-p53c-x4wp (2026-03-25 / CVE-2026-1519: BIND 9 DNSSEC validation DoS)
- https://github.com/advisories/GHSA-xmqp-6cj2-2hh3 (2025-10-22 / CVE-2025-40778: BIND 9 cache poisoning / record injection)
- https://github.com/advisories/GHSA-gqgx-hgvf-f75f (2025-05-21 / CVE-2025-40775: BIND 9 TSIG assertion failure DoS)
### Official References
- https://bind9.readthedocs.io/en/stable/reference.html
- https://bind9.readthedocs.io/en/stable/dnssec-guide.html
- https://bind9.readthedocs.io/en/stable/chapter5.html
- https://bind9.readthedocs.io/en/v9.18.13/reference.html

## P08: `proftpd-conf-ftp-tls-chroot-security-auditor--g15u--p08` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues & Advisories
- https://github.com/proftpd/proftpd/issues/2170 (2026-06-23: `<Directory>/<Limit>` bypass mitigated by `DefaultRoot` chroot)
- https://github.com/advisories/ghsa-wxc2-grp8-f55h (2026-07-20 / CVE-2026-63090: ProFTPD heap-based vulnerability)
- https://github.com/proftpd/proftpd/issues/1931 (2025-04-18: `mod_tls` `TLSEngine on`, `TLSProtocol`, `TLSRequired` FTPS issue)
- https://github.com/advisories/GHSA-cf42-x7h8-3v3q (2025-02-06 / CVE-2024-57392: ProFTPD remote buffer overflow)
- https://github.com/advisories/GHSA-mw3w-3jx9-mhff (2024-11-28 / CVE-2024-48651: ProFTPD GID 0 privilege escalation)
### Official References
- http://www.proftpd.org/docs/contrib/mod_tls.html
- http://www.proftpd.org/docs/directives/configuration_full.html
- http://www.proftpd.org/docs/howto/TLS.html
- http://www.proftpd.org/docs/howto/Limit.html

## P09: `etcd-config-yaml-tls-rbac-security-auditor--g15u--p09` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues & Advisories
- https://github.com/advisories/GHSA-xg4h-6gfc-h4m8 (2026-07-23 / CVE-2026-73499: etcd Watch API authorization bypass)
- https://github.com/advisories/GHSA-q8m4-xhhv-38mg (2026-03-20 / CVE-2026-33413: etcd multi-API auth bypass)
- https://github.com/etcd-io/etcd/issues/19691 (2025-03-28: etcd YAML `client-transport-security`, `enable-pprof`, SAN check)
- https://github.com/advisories/GHSA-93mf-426m-g6x9 (2025-09-09: CoreDNS DNS cache pinning via exposed etcd)
- https://github.com/etcd-io/etcd/issues/16802 (2023-10-20: etcd mTLS intermediate CA certificate verification)
### Official References
- https://etcd.io/docs/v3.6/op-guide/security/
- https://etcd.io/docs/v3.6/op-guide/configuration/
- https://etcd.io/docs/v3.6/op-guide/authentication/rbac/

## P10: `electrostatics-fieldlines-equipotential-sandbox--g15u--p10` (A, 交互沙盒)
- OpenStax University Physics Vol. 2 — Gauss's Law: https://openstax.org/books/university-physics-volume-2/pages/6-2-explaining-gausss-law
- OpenStax University Physics Vol. 2 — Equipotential Surfaces: https://openstax.org/books/university-physics-volume-2/pages/7-5-equipotential-surfaces-and-conductors
- ComPADRE PhET Charges and Fields: https://www.compadre.org/precollege/items/detail.cfm?ID=13781&Relations=1
- PhysicsDaily Gauss's Law Interactive Explorer: https://physicsdaily.github.io/simulations/gauss-law-electric-flux/

## P11: `hashi-bridges-connectivity-csp-solver-studio--g15u--p11` (A, 交互解谜)
- Nikoli Official Hashiwokakero Rules: https://www.nikoli.co.jp/en/puzzles/hashiwokakero/
- Andersson (2009), *Hashiwokakero is NP-complete*: https://www.semanticscholar.org/paper/Hashiwokakero-is-NP-complete-Andersson/c4e6b90f43ba014aae838a83b6bce371509e6ce7
- `PhoenixSmaug/hashi`: https://github.com/PhoenixSmaug/hashi
- `erthium/hashiwokakero`: https://github.com/erthium/hashiwokakero

## P12: `apollonian-gasket-descartes-circle-loom--g15u--p12` (B, 视觉艺术)
- Lagarias, Mallows & Wilks (2002), *Beyond the Descartes Circle Theorem* (arXiv): https://arxiv.org/abs/math/0101066
- Lagarias, Mallows & Wilks (2002) Author PDF: https://websites.umich.edu/~lagarias/doc/descartes.pdf
- Paul Bourke — Apollony Fractal: https://paulbourke.net/fractals/apollony/
- Paul Bourke — Apollonian Fractal PDF: https://paulbourke.net/papers/apollony/apollony.pdf

## P13: `marching-squares-metaballs-isocontour-studio--g15u--p13` (D, 创作工具)
- Jamie Wong — Metaballs and Marching Squares: https://jamie-wong.com/2014/08/19/metaballs-and-marching-squares/
- Nielson & Hamann (1991), *The Asymptotic Decider* (Stanford PDF): https://graphics.stanford.edu/courses/cs164-10-spring/Handouts/paper_p83-nielson.pdf
- Newman & Yi (2006), *Survey of Marching Cubes* (ETH Zurich PDF): https://cgl.ethz.ch/teaching/scivis_common/Literature/Newman06.pdf
- Wikipedia — Marching Squares: https://en.wikipedia.org/wiki/Marching_squares

## P14: `svm-smo-linear-vs-rbf-margin-sim--g15u--p14` (E, AI 系统)
- Platt (1998), *Sequential Minimal Optimization* (MSR PDF): https://www.microsoft.com/en-us/research/wp-content/uploads/1998/04/sequential-minimal-optimization.pdf
- Cortes & Vapnik (1995), *Support-Vector Networks* (PDF): https://www.marenglenbiba.net/dm/cortes_vapnik95.pdf
- scikit-learn `SVC` API Docs: https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html
- scikit-learn SVM Margins Example: https://sklearn.org/1.8/auto_examples/svm/plot_svm_margin.html

## P15: `trie-radix-patricia-ac-automaton-sim--g15u--p15` (G, 基础系统)
- Aho & Corasick (1975), *Efficient String Matching* (PDF): https://cr.yp.to/bib/1975/aho.pdf
- Morrison (1968), *PATRICIA* (JACM PDF): https://oneofus.la/have-emacs-will-hack/files/PatriciaTrie-JACM1968.pdf
- CP-Algorithms — Aho-Corasick Algorithm: https://cp-algorithms.com/string/aho_corasick.html
- arXiv `1403.1305` — Performing Better with Aho-Corasick: https://arxiv.org/pdf/1403.1305

## P16: `hamming-secdec-interleaving-ecc-sim--g15u--p16` (G, 基础系统)
- Hamming (1950), *Error Detecting and Error Correcting Codes* (BSTJ PDF): https://vtda.org/pubs/BSTJ/vol29-1950/articles/bstj29-2-147.pdf
- Wikipedia — Hamming Code: https://en.wikipedia.org/wiki/Hamming_code
- Wikipedia — Error Correction Code: https://en.wikipedia.org/wiki/Error_correction_code
- FIT NEU — Hamming Codes & Interleaving: https://fit.neu.edu.vn/en/post/hamming-codes-detecting-and-correcting-bit-errors-in-data-transmission-and-storage
