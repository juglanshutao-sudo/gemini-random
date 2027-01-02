# Batch 20261230-g21a Verified Reference & Demand Evidence Registry

All URLs below were retrieved verbatim from live `google:search` results during Wave-1 research on `2026-12-30`.

## P01: `tsp-2opt-vs-3opt-vs-sa-vs-held-karp-bench--g21a--p01` (F, 探索研发)
- Held & Karp (1962) *A Dynamic Programming Approach to Sequencing Problems*: https://epubs.siam.org/doi/10.1137/0110015
- Lin & Kernighan (1973) *An Effective Heuristic Algorithm for the Traveling-Salesman Problem*: https://www.cs.princeton.edu/~bwk/btl.mirror/tsp.pdf
- Kirkpatrick, Gelatt & Vecchi (1983) *Optimization by Simulated Annealing*: http://wexler.free.fr/library/files/kirkpatrick%20(1983)%20optimization%20by%20simulated%20annealing.pdf
- Christofides (1976 / 2022) *Worst-Case Analysis of a New Heuristic for the Travelling Salesman Problem*: https://d-nb.info/1259950611/34
- Concorde TSP Solver (University of Waterloo): https://www.math.uwaterloo.ca/tsp/concorde/
- TSPLIB (Reinelt, Heidelberg University): https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/

## P02: `topic-model-lda-gibbs-vs-nmf-vs-lsa-coherence-lab--g21a--p02` (E, 探索研发)
- Blei, Ng & Jordan (2003) *Latent Dirichlet Allocation* (JMLR): https://www.jmlr.org/papers/volume3/blei03a/blei03a.pdf
- Griffiths & Steyvers (2004) *Finding scientific topics* (PNAS): https://www.pnas.org/doi/10.1073/pnas.0307752101
- Lee & Seung (1999) *Learning the parts of objects by non-negative matrix factorization* (PubMed): https://pubmed.ncbi.nlm.nih.gov/10548103/
- scikit-learn `NMF` official docs: https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.NMF.html
- Newman et al. (2010) *Automatic Evaluation of Topic Coherence* (NAACL-HLT): https://aclanthology.org/N10-1012/
- Mimno et al. (2011) *Optimizing Semantic Coherence in Topic Models* (EMNLP): https://aclanthology.org/D11-1024/
- Deerwester et al. (1990) *Indexing by Latent Semantic Analysis*: https://www.researchgate.net/publication/303802749_Indexing_by_Latent_Semantic_Analysis

## P03: `knapsack-01-dp-vs-bnb-vs-mitm-vs-fptas-bench--g21a--p03` (G, 探索研发)
- Martello & Toth (1990) *Knapsack Problems: Algorithms and Computer Implementations*: http://yalma.fime.uanl.mx/~roger/work/teaching/class_MILP/Docs/1990%20Knapsack%20Problems.pdf
- Kellerer, Pferschy & Pisinger (2004) *Knapsack Problems* (EconPapers): https://econpapers.repec.org/RePEc:spr:sprbok:978-3-540-24777-7
- Horowitz & Sahni (1974) *Computing Partitions with Applications to the Knapsack Problem*: https://www.cise.ufl.edu/~sahni/papers/computingPartitions.pdf
- Ibarra & Kim (1975) *Fast Approximation Algorithms for the Knapsack and Sum of Subset Problems* (DBLP): https://dblp.org/pid/83/6027
- Ibarra & Kim (1975) NDLI ACM metadata: https://ndl.iitkgp.ac.in/re_document/acm_dl/1234567_acm/4367

## P04: `convex-qp-active-set-vs-ipm-vs-admm-vs-osqp-bench--g21a--p04` (F, 探索研发)
- Nocedal & Wright (2006) *Numerical Optimization* 2nd ed.: https://convexoptimization.com/TOOLS/nocedal.pdf
- Stellato et al. (2020) *OSQP: An Operator Splitting Solver for Quadratic Programs* (arXiv): https://arxiv.org/abs/1711.08013
- SciPy `scipy.optimize.minimize` docs: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.minimize.html
- SciPy `SLSQP` docs: https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.minimize-slsqp.html
- SciPy `trust-constr` docs: https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.minimize-trustconstr.html
- Boyd & Vandenberghe (2004/2009) *Convex Optimization*: https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf

## P05: `mattermost-config-json-auth-ssrf-tls-security-auditor--g21a--p05` (C, 真实需求)
### Demand Evidence
- Security Updates | Mattermost Documentation: https://docs.mattermost.com/security-guide/security-updates
- NVD - CVE-2026-96259 (CWE-918 SSRF in Mattermost OAuth): https://nvd.nist.gov/vuln/detail/CVE-2026-96259
- CVE-2026-4339 | SecAlerts (SSRF via unvalidated attachment URLs): https://secalerts.co/vulnerability/CVE-2026-4339
- CVE-2026-22892 | SentinelOne (MMSA-2025-00550 auth bypass): https://www.sentinelone.com/vulnerability-database/cve-2026-22892/
- CVE-2026-2462 | SentinelOne (MMSA-2025-00528 RCE via default admin credentials): https://www.sentinelone.com/vulnerability-database/cve-2026-2462/
### Official Docs & References
- Environment configuration settings | Mattermost Docs: https://docs.mattermost.com/administration-guide/configure/environment-configuration-settings
- Network ports and outbound proxy | Mattermost Docs: https://docs.mattermost.com/deployment-guide/server/prepare-network
- Authentication configuration settings | Mattermost Docs: https://docs.mattermost.com/administration-guide/configure/authentication-configuration-settings
- Security Guide | Mattermost Docs: https://docs.mattermost.com/security-guide/security-guide-index

## P06: `gitlab-rb-auth-tls-ssrf-runner-security-auditor--g21a--p06` (C, 真实需求)
### Demand Evidence
- GitLab CVE-2025-6454 SSRF via Webhook Custom Headers | ZeroPath: https://zeropath.com/blog/gitlab-cve-2025-6454-ssrf-webhook-summary
- Security NEXT — GitLab Patch Release 18.3.2 / 18.2.6 / 18.1.6: https://www.security-next.com/174431
- CERT-EU Security Advisory 2025-020: https://cert.europa.eu/publications/security-advisories/2025-020/
- GitLab Multiple Vulnerabilities | HKCERT: https://www.hkcert.org/security-bulletin/gitlab-multiple-vulnerabilities_20250815
### Official Docs & References
- Hardening - Configuration Recommendations | GitLab Docs: https://docs.gitlab.com/security/hardening_configuration_recommendations/
- Configure SSL for a Linux package installation | GitLab Docs: https://docs.gitlab.com/omnibus/settings/ssl/
- NGINX settings | GitLab Docs: https://docs.gitlab.com/omnibus/settings/nginx/
- Filtering outbound requests | GitLab Docs: https://docs.gitlab.com/security/webhooks/

## P07: `n8n-env-auth-webhook-sandbox-security-auditor--g21a--p07` (C, 真实需求)
### Demand Evidence
- Security Advisories · n8n-io/n8n: https://github.com/n8n-io/n8n/security/advisories
- NVD - CVE-2026-21858 (GHSA-v4pr-fm98-w9pg Critical RCE): https://nvd.nist.gov/vuln/detail/CVE-2026-21858
- NVD - CVE-2026-33696 (GHSA-mxrg-77hm-89hv Critical RCE): https://nvd.nist.gov/vuln/detail/cve-2026-33696
- NVD - CVE-2026-33660 (GHSA-58qr-rcgv-642v local file read / RCE): https://nvd.nist.gov/vuln/detail/CVE-2026-33660
- NVD - CVE-2026-27495 (JS Task Runner sandbox escape): https://nvd.nist.gov/vuln/detail/CVE-2026-27495
### Official Docs & References
- Security environment variables | n8n Docs: https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/security
- Security checklist for production | n8n Docs: https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/security-checklist
- Security | Deploy - n8n Docs: https://docs.n8n.io/deploy/host-n8n/configure-n8n/security
- Use environment variables | n8n Docs: https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables

## P08: `matrix-synapse-homeserver-yaml-tls-reg-ssrf-security-auditor--g21a--p08` (C, 真实需求)
### Demand Evidence
- Security Advisories · element-hq/synapse: https://github.com/element-hq/synapse/security/advisories
- NVD - CVE-2025-30355 (GHSA-v56r-hwv5-mxg6 federation DoS): https://nvd.nist.gov/vuln/detail/CVE-2025-30355
- NVD - CVE-2024-37302 (GHSA-4mhg-xv73-xq2x unauthenticated media DoS): https://nvd.nist.gov/vuln/detail/CVE-2024-37302
- NVD - CVE-2023-32683 (GHSA-98px-6486-j7qc CWE-918 SSRF): https://nvd.nist.gov/vuln/detail/cve-2023-32683
- Synapse CVEs | OpenCVE: https://app.opencve.io/cve/?product=synapse&vendor=matrix
### Official Docs & References
- Configuration Manual - Synapse (latest): https://element-hq.github.io/synapse/latest/usage/configuration/config_documentation.html
- Configuration Manual - Synapse (v1.127, macaroon_secret_key): https://element-hq.github.io/synapse/v1.127/usage/configuration/config_documentation.html?highlight=macaroon_secret_key
- Upgrading between Synapse Versions (v1.120): https://element-hq.github.io/synapse/v1.120/upgrade.html
- Configuring a Reverse Proxy - Synapse: https://element-hq.github.io/synapse/latest/reverse_proxy.html?ref=lipown.cz

## P09: `jellyfin-network-xml-https-proxy-auth-security-auditor--g21a--p09` (C, 真实需求)
### Demand Evidence
- GHSA-jh22-fw8w-2v9x | jellyfin/jellyfin (SSRF + arbitrary file read): https://github.com/jellyfin/jellyfin/security/advisories/GHSA-jh22-fw8w-2v9x
- GHSA-j2hf-x4q5-47j3 | jellyfin/jellyfin (Critical RCE via subtitle path traversal): https://github.com/jellyfin/jellyfin/security/advisories/GHSA-j2hf-x4q5-47j3
- GHSA-2c3c-r7gp-q32m | jellyfin/jellyfin (FFmpeg argument injection): https://github.com/jellyfin/jellyfin/security/advisories/GHSA-2c3c-r7gp-q32m
- GHSA-jg92-mrxq-vv75 | jellyfin/jellyfin (Authenticated path traversal): https://github.com/jellyfin/jellyfin/security/advisories/GHSA-jg92-mrxq-vv75
- CVE-2026-126499 | CVE Record: https://www.cve.org/CVERecord?id=CVE-2026-126499
### Official Docs & References
- Networking | Jellyfin Docs: https://jellyfin.org/docs/general/post-install/networking/
- Reverse Proxy | Jellyfin Docs: https://jellyfin.org/docs/general/post-install/networking/reverse-proxy/
- Monitoring | Jellyfin Docs: https://jellyfin.org/docs/general/post-install/networking/advanced/monitoring/
- Caddy Reverse Proxy | Jellyfin Docs: https://jellyfin.org/docs/general/post-install/networking/reverse-proxy/caddy/

## P10: `lorenz-rossler-chen-strange-attractor-rk4-sandbox--g21a--p10` (A, 原创体验)
- Lorenz (1963) *Deterministic Nonperiodic Flow* (AMS Journals): https://journals.ametsoc.org/view/journals/atsc/20/2/1520-0469_1963_020_0130_dnf_2_0_co_2.xml
- Lorenz (1963) Full-text PDF (UVM): https://cdanfort.w3.uvm.edu/research/lorenz-1963.pdf
- Chen & Ueta (1999) *Yet Another Chaotic Attractor* (World Scientific): https://www.worldscientific.com/doi/pdf/10.1142/S0218127499001024
- Runge-Kutta methods (Scholarpedia): http://www.scholarpedia.org/article/Runge-Kutta_methods

## P11: `hidato-number-path-csp-solver-studio--g21a--p11` (A, 原创体验)
- Itai, Papadimitriou & Szwarcfiter (1982) *Hamilton Paths in Grid Graphs* (TU Braunschweig PDF): https://www.ibr.cs.tu-bs.de/courses/ws2223/ag/papers/Ch8/1982-Itai_GridGraphs.pdf
- ASP-Completeness of Hamiltonicity in Grid Graphs (arXiv:2405.08377): https://arxiv.org/abs/2405.08377
- Hidato (Wikipedia): https://en.wikipedia.org/wiki/Hidato
- Constraint satisfaction problem (Wikipedia): https://en.wikipedia.org/wiki/Constraint_satisfaction_problem

## P12: `brusselator-hopf-turing-oscillator-pattern-loom--g21a--p12` (B, 原创体验)
- Prigogine & Lefever (1968) *Symmetry Breaking Instabilities in Dissipative Systems. II* (AIP): https://pubs.aip.org/aip/jcp/article/48/4/1695/83930/Symmetry-Breaking-Instabilities-in-Dissipative
- Turing (1952) *The chemical basis of morphogenesis* (Royal Society): https://royalsocietypublishing.org/rstb/article/237/641/37/112910/The-chemical-basis-of-morphogenesis
- Andronov-Hopf bifurcation (Scholarpedia): http://www.scholarpedia.org/article/Andronov-Hopf_bifurcation
- Brusselator (Wikipedia): https://en.wikipedia.org/wiki/Brusselator

## P13: `loop-subdivision-triangle-mesh-inspector--g21a--p13` (D, 原创体验)
- Loop (1987) *Smooth Subdivision Surfaces Based on Triangles* (Microsoft Research PDF): https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/thesis-10.pdf
- Loop (1987) Publication Record (Microsoft Research): https://www.microsoft.com/en-us/research/publication/smooth-subdivision-surfaces-based-on-triangles/
- Pixar OpenSubdiv Official Site: https://www.opensubdiv.org/
- Stam (1998) *Evaluation of Loop Subdivision Surfaces* (Semantic Scholar): https://www.semanticscholar.org/paper/Evaluation-of-Loop-Subdivision-Surfaces-Stam/50da9a8f3c23e5c5c049ee39faee90240fe84700

## P14: `td0-vs-tdlambda-eligibility-traces-prediction-sim--g21a--p14` (E, 原创体验)
- Sutton (1988) *Learning to Predict by the Methods of Temporal Differences*: http://incompleteideas.net/papers/sutton-88-with-erratum.pdf
- Sutton & Barto (2018) *Reinforcement Learning: An Introduction* 2nd ed.: http://incompleteideas.net/book/the-book-2nd.html
- Sutton & Barto (2018) Complete PDF Draft: http://incompleteideas.net/book/bookdraft2018jan1.pdf
- Temporal Difference Learning (Scholarpedia): http://www.scholarpedia.org/article/TD-learning

## P15: `bplus-tree-range-scan-split-merge-engine--g21a--p15` (G, 原创体验)
- Graefe (2011) *Modern B-Tree Techniques* (Emerald): https://www.emerald.com/ftdbs/article/3/4/203/1330362/Modern-B-Tree-Techniques
- Graefe (2011) Full-Text PDF: https://artefacts-discovery.researcher.life/full_text_files/DA-2/c9/c940caa40ffc3019ab3b9a8a081bacbd/full_text/wVPoxkabgWTzfMVe1vmqQJ65bJk2URZ2fYwm65jM%2Brk%3D.pdf
- Bayer & McCreight (1972) / Comer (1979) reference index: https://learnalgorithms.dev/concepts/advanced-data-structures/references
- BPlusTree documentation reference: https://api.flix.dev/BPlusTree.html

## P16: `blake2s-rfc7693-keyed-mac-hash-sim--g21a--p16` (G, 原创体验)
- RFC 7693 Official RFC Editor Info Page: https://www.rfc-editor.org/info/rfc7693/
- RFC 7693 IETF Datatracker HTML: https://datatracker.ietf.org/doc/html/RFC7693
- BLAKE2 Official Website: https://www.blake2.net/
- Aumasson et al. (2013) *BLAKE2: simpler, smaller, fast as MD5* PDF: https://www.blake2.net/blake2.pdf
