# Batch 14 (`20261230-g14t`) Verified References & Real-Demand Evidence

Verified on 2026-12-30 via live `google:search` across three independent Wave-1 research subagents.

## P01: `rootfinding-newton-vs-halley-vs-brent-vs-secant-lab--g14t--p01` (F, 探索研发)
- R. P. Brent (1973), *Algorithms for Minimization without Derivatives*: https://maths-people.anu.edu.au/brent/pd/rpb011a.pdf
- `scipy.optimize.root_scalar` Official Manual: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.root_scalar.html
- `scipy.optimize.root_scalar(method='brentq')` Official Manual: https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.root_scalar-brentq.html
- SciPy `_zeros_py.py` Source on GitHub: https://github.com/scipy/scipy/blob/master/scipy/optimize/_zeros_py.py
- Halley's Method Reference: https://en.wikipedia.org/wiki/Halley%27s_method

## P02: `dimred-pca-vs-kpca-vs-mds-vs-isomap-manifold-lab--g14t--p02` (E, 探索研发)
- Schölkopf, Smola, & Müller (1998), *Nonlinear Component Analysis as a Kernel Eigenvalue Problem* (PDF): https://www.mlpack.org/papers/kpca.pdf
- Schölkopf, Smola, & Müller (1998), MIT Press *Neural Computation*: https://direct.mit.edu/neco/article/10/5/1299/6193/Nonlinear-Component-Analysis-as-a-Kernel
- Tenenbaum, de Silva, & Langford (2000), *Isomap* (*Science* 290, PubMed): https://pubmed.ncbi.nlm.nih.gov/11125149/
- scikit-learn Manifold Learning User Guide: https://scikit-learn.org/stable/modules/manifold.html
- scikit-learn `KernelPCA` API Docs: https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.KernelPCA.html

## P03: `maxflow-edmondskarp-vs-dinic-vs-pushrelabel-bench--g14t--p03` (G, 探索研发)
- Edmonds & Karp (1972), *Theoretical Improvements in Algorithmic Efficiency for Network Flow Problems*: https://web.eecs.umich.edu/~pettie/matching/Edmonds-Karp-network-flow.pdf
- Goldberg & Tarjan (1988), *A New Approach to the Maximum-Flow Problem* (Push-Relabel): https://www.cs.princeton.edu/courses/archive/fall03/cs528/handouts/a%20new%20approach.pdf
- CP-Algorithms — Dinic's Algorithm: https://cp-algorithms.com/graph/dinic.html
- NetworkX `maximum_flow` Docs: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.flow.maximum_flow.html
- Dinic's Algorithm Reference: https://en.wikipedia.org/wiki/Dinic%27s_algorithm

## P04: `matcomp-als-vs-sgd-vs-softimpute-vs-svp-lab--g14t--p04` (E, 探索研发)
- Candès & Recht (2009), *Exact Matrix Completion via Convex Optimization* (arXiv): https://arxiv.org/abs/0805.4471
- Candès & Recht (2009) Author PDF: https://people.eecs.berkeley.edu/~brecht/papers/08.Candes.Recht.MatrixCompletion.pdf
- Mazumder, Hastie, & Tibshirani (2010), *Soft-Impute* (JMLR): https://www.jmlr.org/papers/v11/mazumder10a.html
- Jain, Meka, & Dhillon (2010), *Guaranteed Rank Minimization via Singular Value Projection* (NeurIPS): https://proceedings.neurips.cc/paper_files/paper/3904-guaranteed-rank-minimization-via-singular-value-projection.pdf
- Koren, Bell, & Volinsky (2009), *Matrix Factorization Techniques for Recommender Systems*: https://www.semanticscholar.org/paper/Matrix-Factorization-Techniques-for-Recommender-Koren-Bell/d4bbcc842f22547eaf5884251eaa68251895dccb
- Zhou et al. (2008), *Large-Scale Parallel Collaborative Filtering for the Netflix Prize* (ALS-WR): https://www.researchgate.net/publication/220788980_Large-Scale_Parallel_Collaborative_Filtering_for_the_Netflix_Prize

## P05: `openvpn-server-conf-tls-cipher-security-auditor--g14t--p05` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/wfg/docker-openvpn-client/issues/94 (2023-01-25: deprecated `--cipher AES-256-CBC` missing in `--data-ciphers`)
- https://github.com/OpenVPN/openvpn/issues/530 (2024-04-04: `comp-lzo yes` / VORACLE compression security warning)
- https://github.com/OpenVPN/openvpn/issues/899 (2025-11-04: `duplicate-cn` + `reneg-sec` memory growth / management hang)
- https://github.com/OpenVPN/openvpn/issues/1089 (2026-08-03: `tls-crypt-v2` handshake unwrap error)
- https://github.com/OpenVPN/openvpn/issues/1210 (2026-12-23: server `compress migrate` overriding client `allow-compression no`)
### Official References
- https://openvpn.net/community-docs/community-articles/openvpn-2-6-manual/
- https://community.openvpn.net/Pages/CipherNegotiation
- https://community.openvpn.net/Security%20Announcements/SWEET32

## P06: `coredns-corefile-dns-security-auditor--g14t--p06` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/coredns/coredns/issues/6059 (2023-04-30: `forward` plugin per-nameserver `tls_servername` SNI gap)
- https://github.com/coredns/coredns/issues/6076 (2023-05-05: forwarding loop failure in Kubespray deployment)
- https://github.com/coredns/coredns/issues/6166 (2023-06-18: `transfer` plugin AXFR failure on large zonefiles)
- https://github.com/coredns/coredns/issues/7196 (2025-03-11: internal DNS queries leaked to upstream due to Corefile misconfiguration)
- https://github.com/coredns/coredns/issues/7198 (2025-03-11: `transfer { to * }` + `forward`/`tls://` config issues)
### Official References
- https://coredns.io/plugins/forward/
- https://coredns.io/plugins/transfer/
- https://coredns.io/plugins/tls/

## P07: `vsftpd-conf-ftp-tls-security-auditor--g14t--p07` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues & Advisories
- https://github.com/fauria/docker-vsftpd/issues/80 (2023-05-01: vsftpd container permission misconfiguration prompting weakened security options)
- https://github.com/advisories/GHSA-7p6v-p85q-3jvw (2025-07-21 / CVE-2025-44654: `chroot_local_user` configuration vulnerability allowing host filesystem escape)
- https://github.com/fauria/docker-vsftpd/issues (2023–2026 index: `#96` 2025-08-25 root filesystem compromise, `#95` 2025-06-05 `pasv_address_resolve`, `#88` 2024-01-05 TLS/FileZilla connectivity)
- https://github.com/fauria/docker-vsftpd/issues/1 (active 2023-03-20: passive port & unencrypted FTP warning misconfiguration)
### Official References
- https://manpages.debian.org/unstable/vsftpd/vsftpd.conf.5.en.html
- https://linux.die.net/man/5/vsftpd.conf
- https://github.com/InfrastructureServices/vsftpd/blob/master/vsftpd.conf.5

## P08: `smb-conf-samba-security-hardening-auditor--g14t--p08` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/openwrt/packages/issues/25605 (2024-12-24: deprecated `ntlm auth = ntlmv1-permitted`, `map to guest = Bad User`, `server min protocol = NT1`)
- https://github.com/ServerContainers/samba/issues/152 (2025-01-22: `wide links = Yes` and `[Public]` share misconfiguration)
- https://github.com/dperson/samba/issues/465 (2025-03-18: `map to guest = Bad User` + `server min protocol = SMB2` share issues)
- https://github.com/fortra/impacket/issues/2277 (2026-09-01: SMB 3.1.1 guest session signing mismatch)
- https://github.com/brickbots/PiFinder/issues/687 (2026-11-07: `map to guest = bad user` + `guest ok = yes` breaking Windows 11 24H2 mandatory signing)
### Official References
- https://www.samba.org/samba/docs/current/man-html/smb.conf.5.html
- https://wiki.samba.org/index.php/Hardening_Samba_as_an_AD_DC
- https://wiki.samba.org/index.php/Samba_Security_Documentation

## P09: `nats-server-conf-tls-auth-security-auditor--g14t--p09` (C, 真实需求)
### Real-Demand 2023–2026 GitHub Issues
- https://github.com/nats-io/nats-server/issues/5124 (2024-02-23: TLS handshake timeout when plaintext probes hit TLS port 4222)
- https://github.com/nats-io/nats-server/issues/6407 (2025-01-24: multi-domain cluster TLS & `allow_non_tls` errors)
- https://github.com/nats-io/nats-server/issues/6928 (2025-05-28: `no_auth_user` silent failure with bcrypt hashes vs plaintext passwords)
- https://github.com/nats-io/nats-server/issues/7650 (2025-12-15: JetStream auth callout permission misconfiguration)
- https://github.com/nats-io/nats-server/issues/7927 (2026-03-09: `allow_non_tls: true` and `http_port: 8222` edge TLS termination)
- https://github.com/nats-io/nats-server/issues/9032 (2026-12-13: untrusted operator JWT persistence in `DirAccResolver`)
### Official References
- https://docs.nats.io/learn/security/encryption
- https://docs.nats.io/concepts/security
- https://docs.nats.io/learn/monitoring/monitoring-endpoints

## P10: `nbody-barnes-hut-quadtree-galaxy-sandbox--g14t--p10` (A, 交互沙盒)
- Barnes & Hut (1986) *Nature* 324 Citation: https://www.scirp.org/reference/referencespapers?referenceid=2038031
- The Barnes-Hut Algorithm (arbor.js): https://arborjs.org/docs/barnes-hut
- The Barnes-Hut Approximation (Jeff Heer): https://jheer.github.io/barnes-hut/
- Princeton COS 126 Barnes-Hut Spec: https://www.cs.princeton.edu/courses/archive/fall03/cs126/assignments/barnes-hut.html
- UC Berkeley CS267 Lecture Notes: https://people.eecs.berkeley.edu/~demmel/cs267/lecture26/lecture26.html
- `arnavlul/BarnesHutSimulation`: https://github.com/arnavlul/BarnesHutSimulation/

## P11: `nurikabe-island-stream-csp-solver-studio--g14t--p11` (A, 交互解谜)
- Nikoli Official Nurikabe Rules: https://www.nikoli.co.jp/en/puzzles/nurikabe/
- Holzer, Klein & Kutrib — NP-Completeness of Nurikabe: https://www.semanticscholar.org/paper/On-The-NP-Completeness-of-The-Nurikabe-Pencil-and-Holzer-Klein/4855b7160c651c8cc883def72348463fd77cdbed
- `microsoft/nurikabe`: https://github.com/microsoft/nurikabe
- `turtlegraphics/nurikabe`: https://github.com/turtlegraphics/nurikabe
- Radboud Thesis on Connectivity Puzzles: https://www.cs.ru.nl/bachelors-theses/2021/Gerhard_van_der_Knijff___1006946___Solving_and_generating_puzzles_with_a_connectivity_constraint.pdf

## P12: `strange-attractor-clifford-dejong-density-loom--g14t--p12` (B, 视觉艺术)
- Paul Bourke — Clifford Attractors: https://paulbourke.net/fractals/clifford/
- Paul Bourke — Peter de Jong Attractors: https://paulbourke.net/fractals/peterdejong/
- Paul Bourke — Gumowski-Mira Attractor: https://paulbourke.net/fractals/GumowskiMira/
- Gumowski & Mira (1980) Reference: https://www.semanticscholar.org/paper/Recurrences-and-Discrete-Dynamic-Systems-Gumowski-Mira/3c9942ccdad2a3e93677fe27da234fd9e286fc78
- `evoluteur/strange-attractors`: https://github.com/evoluteur/strange-attractors

## P13: `polygon-earclip-visibility-raycast-studio--g14t--p13` (D, 创作工具)
- David Eberly — Triangulation by Ear Clipping: https://www.geometrictools.com/Documentation/TriangulationByEarClipping.pdf
- `mapbox/earcut`: https://github.com/mapbox/earcut
- Red Blob Games — 2D Visibility: https://www.redblobgames.com/articles/visibility/
- CGAL 2D Visibility User Manual: https://doc.cgal.org/latest/Visibility_2/index.html

## P14: `bayes-naive-vs-logistic-vs-lda-qda-boundary-sim--g14t--p14` (E, AI 系统)
- Ng & Jordan (2001), *On Discriminative vs. Generative Classifiers* (NeurIPS PDF): https://proceedings.neurips.cc/paper_files/paper/2001/file/7b7a53e239400a13bd6be6c91c4f6c4e-Paper.pdf
- scikit-learn LDA & QDA User Guide: https://scikit-learn.org/stable/modules/lda_qda.html
- scikit-learn `GaussianNB` API: https://scikit-learn.org/stable/modules/generated/sklearn.naive_bayes.GaussianNB.html
- scikit-learn `LogisticRegression` API: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html

## P15: `fenwick-bit-vs-segment-tree-lazy-range-sim--g14t--p15` (G, 基础系统)
- Fenwick (1994), *A New Data Structure for Cumulative Frequency Tables*: https://blogs.asarkar.com/assets/docs/algorithms/Fenwick%20Tree%20-%20Fenwick.pdf
- CP-Algorithms — Fenwick Tree: https://cp-algorithms.com/data_structures/fenwick.html
- CP-Algorithms — Segment Tree: https://cp-algorithms.com/data_structures/segment_tree.html
- CP-Algorithms — Sparse Table: https://cp-algorithms.com/data_structures/sparse-table.html

## P16: `checksum-crc32-adler32-fnv1a-collision-sim--g14t--p16` (G, 基础系统)
- RFC 1950 (Adler-32 / ZLIB): https://docbox.etsi.org/reference/ietf/RFC/RFC1950.pdf
- IETF FNV Internet-Draft (`draft-eastlake-fnv-22`): https://www.ietf.org/archive/id/draft-eastlake-fnv-22.html
- `aappleby/smhasher` (MurmurHash3): https://github.com/aappleby/smhasher
- RFC 3385 (iSCSI CRC-32C Castagnoli): https://datatracker.ietf.org/doc/html/rfc3385
- Ross Williams (1993), *A Painless Guide to CRC Error Detection Algorithms*: https://ceng2.ktu.edu.tr/~cevhers/ders_materyal/bil311_bilgisayar_mimarisi/supplementary_docs/crc_algorithms.pdf
