# Batch `20261230-g19y` — 选题立项、参照调研与需求证据总表

- 批次号：`20261230-g19y`（第 19 批次，总作品数 `288 -> 304`）
- 配额核验：16 项全新作品（探索研发 `4` 项 `P01–P04`；公开可核验真实需求实用工具 `5` 项 `P05–P09`；原创交互/视觉/AI/系统体验 `7` 项 `P10–P16`），与历史 288 项零重复。

## P01–P04 探索研发项目（每项 ≥4 权威参照）

1. **P01 `linear-direct-lu-vs-cholesky-vs-qr-householder-lab--g19y--p01`** (F, 探索研发)
   - Golub & Van Loan (2013), *Matrix Computations (4th ed.)* — https://epubs.siam.org/doi/book/10.1137/1.9781421407944
   - Higham (2002), *Accuracy and Stability of Numerical Algorithms (2nd ed.)* — https://epubs.siam.org/doi/book/10.1137/1.9780898718027
   - Trefethen & Bau (2022), *Numerical Linear Algebra* — https://epubs.siam.org/doi/book/10.1137/1.9781611977165
   - SciPy `scipy.linalg.solve` — https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve.html
   - SciPy Linear Algebra Tutorial — https://docs.scipy.org/doc/scipy-1.16.2/tutorial/linalg.html

2. **P02 `ica-fastica-vs-infomax-vs-jade-vs-pca-bss-lab--g19y--p02`** (E, 探索研发)
   - Hyvärinen (1999), *Fast and Robust Fixed-Point Algorithms for ICA* — https://www.cs.helsinki.fi/u/ahyvarin/papers/TNN99new.pdf
   - Hyvärinen & Oja (2000), *Independent component analysis: algorithms and applications* — https://pubmed.ncbi.nlm.nih.gov/10946390/
   - Bell & Sejnowski (1995), *An Information-Maximization Approach to Blind Separation* — https://papers.cnl.salk.edu/PDFs/An%20Information-Maximization%20Approach%20to%20Blind%20Separation%20and%20Blind%20Deconvolution%201995-3631.pdf
   - Amari (1998), *Natural Gradient Works Efficiently in Learning* — https://direct.mit.edu/neco/article/10/2/251/6143/Natural-Gradient-Works-Efficiently-in-Learning
   - scikit-learn `FastICA` — https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.FastICA.html

3. **P03 `mincut-karger-vs-stoer-wagner-vs-maxflow-bench--g19y--p03`** (G, 探索研发)
   - Karger (1993), *Global Min-cuts in RNC* — https://people.stfx.ca/tjsmith/lec/W23CSCI435/Kar93.pdf
   - Karger & Stein (1996), *A New Approach to the Minimum Cut Problem* — https://people.csail.mit.edu/karger/Papers/contract.pdf
   - Karger & Stein (1996) Semantic Scholar — https://www.semanticscholar.org/paper/A-new-approach-to-the-minimum-cut-problem-Karger-Stein/9c4f25dc2739b8fff579264374e6ded0679958b5
   - Stoer & Wagner (1997), *A simple min-cut algorithm* — https://www.ndl.gov.in/re_document/acm_dl/1234567_acm/5414
   - NetworkX `stoer_wagner` — https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.connectivity.stoerwagner.stoer_wagner.html

4. **P04 `qmc-sobol-vs-halton-vs-lhs-vs-mc-integration-lab--g19y--p04`** (E, 探索研发)
   - Sobol' (1967), *On the distribution of points in a cube* — https://www.mathnet.ru/eng/zvmmf7334
   - Halton (1960), *On the efficiency of certain quasi-random sequences* — https://eudml.org/doc/131448
   - Owen (2003), *Quasi-Monte Carlo Sampling (SIGGRAPH notes)* — https://artowen.su.domains/reports/siggraph03.pdf
   - Caflisch (1998), *Monte Carlo and quasi-Monte Carlo methods* — https://www.math.ucla.edu/~caflisch/Pubs/Pubs1995-1999/actaNumerica1998.pdf
   - SciPy `scipy.stats.qmc.Sobol` — https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html

## P05–P09 公开可核验真实需求实用工具（每项 ≥3 需求证据 + ≥3 官方文档）

5. **P05 `harbor-yml-tls-trivy-auth-webhook-security-auditor--g19y--p05`** (C, 真实需求)
   - 需求证据：
     - https://nvd.nist.gov/vuln/detail/CVE-2026-4404
     - https://nvd.nist.gov/vuln/detail/CVE-2026-92770
     - https://github.com/golang/vulndb/issues/4876
     - https://nvd.nist.gov/vuln/detail/cve-2025-30086
     - https://github.com/goharbor/harbor/issues/18733
   - 官方参照：
     - https://goharbor.io/docs/edge/install-config/configure-yml-file/
     - https://goharbor.io/docs/main/install-config/configure-internal-tls/
     - https://goharbor.io/docs/main/install-config/configure-https/
     - https://goharbor.io/docs/2.16.0/install-config/

6. **P06 `nomad-hcl-acl-tls-rawexec-security-auditor--g19y--p06`** (C, 真实需求)
   - 需求证据：
     - https://discuss.hashicorp.com/t/hcsec-2026-51-nomad-vulnerable-to-cross-namespace-information-disclosure-in-multiple-endpoints/77929
     - https://nvd.nist.gov/vuln/detail/CVE-2024-10975
     - https://github.com/hashicorp/nomad/issues/23387
     - https://nvd.nist.gov/vuln/detail/cve-2024-1329
     - https://nvd.nist.gov/vuln/detail/cve-2023-1782
   - 官方参照：
     - https://developer.hashicorp.com/nomad/docs/configuration
     - https://developer.hashicorp.com/nomad/docs/architecture/security
     - https://developer.hashicorp.com/nomad/docs/configuration/client
     - https://developer.hashicorp.com/nomad/docs/upgrade/upgrade-specific

7. **P07 `argocd-cm-rbac-tls-repo-security-auditor--g19y--p07`** (C, 真实需求)
   - 需求证据：
     - https://github.com/golang/vulndb/issues/5618
     - https://nvd.nist.gov/vuln/detail/cve-2024-37152
     - https://nvd.nist.gov/vuln/detail/CVE-2024-31989
     - https://nvd.nist.gov/vuln/detail/CVE-2023-23947
   - 官方参照：
     - https://argo-cd.readthedocs.io/en/stable/operator-manual/security/
     - https://argo-cd.readthedocs.io/en/stable/operator-manual/tls/
     - https://argo-cd.readthedocs.io/en/stable/operator-manual/rbac/
     - https://argo-cd.readthedocs.io/en/stable/operator-manual/argocd-rbac-cm-yaml/
     - https://argo-cd.readthedocs.io/en/stable/operator-manual/user-management/

8. **P08 `airflow-cfg-fernet-auth-webserver-security-auditor--g19y--p08`** (C, 真实需求)
   - 需求证据：
     - https://nvd.nist.gov/vuln/detail/CVE-2024-45784
     - https://nvd.nist.gov/vuln/detail/cve-2024-39877
     - https://nvd.nist.gov/vuln/detail/CVE-2024-29733
     - https://nvd.nist.gov/vuln/detail/cve-2023-46288
   - 官方参照：
     - https://airflow.apache.org/docs/apache-airflow/stable/configurations-ref.html
     - https://airflow.apache.org/docs/apache-airflow/stable/security/security_model.html
     - https://airflow.apache.org/docs/apache-airflow/stable/security/secrets/fernet.html
     - https://airflow.apache.org/docs/apache-airflow/stable/security/secrets/index.html

9. **P09 `sonarqube-properties-auth-jdbc-ldap-security-auditor--g19y--p09`** (C, 真实需求)
   - 需求证据：
     - https://www.sentinelone.com/vulnerability-database/cve-2025-59844/
     - https://feedly.com/cve/vendors/sonarsource
     - https://nvd.nist.gov/vuln/detail/CVE-2024-47911
     - https://github.com/wolfi-dev/advisories/blob/main/sonarqube.advisories.yaml
   - 官方参照：
     - https://docs.sonarsource.com/sonarqube-server/2026.1/server-installation/system-properties/common-properties
     - https://docs.sonarsource.com/sonarqube-server/instance-administration/system-functions/security
     - https://docs.sonarsource.com/sonarqube-server/2025.1/instance-administration/encrypting-settings
     - https://docs.sonarsource.com/sonarqube-server/9.8/setup-and-upgrade/configure-and-operate-a-server/operating-the-server

## P10–P16 原创交互/视觉/AI/系统体验项目（每项 ≥3 权威参照）

10. **P10 `three-body-yoshida-choreography-sandbox--g19y--p10`** (A, 原创体验)
    - https://arxiv.org/abs/math/0011268
    - http://eudml.org/doc/121861
    - https://www.semanticscholar.org/paper/Construction-of-higher-order-symplectic-integrators-Yoshida/2530b0f646813c87fd318d5831505c1676ded35c
    - http://www.scholarpedia.org/article/N-body_choreographies
11. **P11 `skyscrapers-visibility-csp-solver-studio--g19y--p11`** (A, 原创体验)
    - https://www.cs.ru.nl/bachelors-theses/2022/Laura_Kolijn___1025724___Generating_and_Solving_Skyscrapers_Puzzles_Using_a_SAT_Solver.pdf
    - https://aaai.org/papers/00362-aaai94-055-a-filtering-algorithm-for-constraints-of-difference-in-csps/
    - https://ijcai.org/proceedings/2024/779
    - https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/towers.html
12. **P12 `sandpile-abelian-bak-tang-wiesenfeld-loom--g19y--p12`** (B, 原创体验)
    - https://link.aps.org/doi/10.1103/PhysRevLett.59.381
    - https://pdodds.w3.uvm.edu/research/papers/others/1987/bak1987a.pdf
    - https://link.aps.org/doi/10.1103/PhysRevLett.64.1613
    - https://www.pnas.org/doi/10.1073/pnas.1812015116
13. **P13 `rational-bezier-conic-nurbs-curve-studio--g19y--p13`** (D, 原创体验)
    - http://home.zcu.cz/~bastl/GM1/the-nurbs-book.pdf
    - https://shop.elsevier.com/books/curves-and-surfaces-for-cagd/farin/978-0-08-095949-8
    - https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/NURBS/RB-conics.html
    - https://pomax.github.io/bezierinfo/
14. **P14 `gibbs-vs-meanfield-ising-2d-phase-sim--g19y--p14`** (E, 原创体验)
    - https://link.aps.org/doi/10.1103/PhysRev.65.117
    - https://link.aps.org/doi/10.1103/PhysRevLett.62.361
    - https://pubs.aip.org/aip/jcp/article/21/6/1087/202680/Equation-of-State-Calculations-by-Fast-Computing
    - https://academic.oup.com/biomet/article-abstract/57/1/97/284580
15. **P15 `bwt-fm-index-backward-search-sim--g19y--p15`** (G, 原创体验)
    - https://www.cs.jhu.edu/~langmea/resources/burrows_wheeler.pdf
    - https://www.khoury.northeastern.edu/home/pandey/courses/cs7280/spring25/papers/fmindex.pdf
    - https://www.semanticscholar.org/paper/Indexing-compressed-text-Ferragina-Manzini/43b52543490aa654705afad0dd6825180ff1b066
    - https://en.wikipedia.org/wiki/FM-index
16. **P16 `ed25519-curve25519-montgomery-ladder-sim--g19y--p16`** (G, 原创体验)
    - https://www.rfc-editor.org/info/rfc7748/
    - https://cr.yp.to/ecdh/curve25519-20060209.pdf
    - https://research.tue.nl/p/en/publications/curve25519-new-diffie-hellman-speed-records/
    - https://wstein.org/edu/124/misc/montgomery.pdf
