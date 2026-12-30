# Batch `20261230-g20z` — 选题立项、参照调研与需求证据总表

- 批次号：`20261230-g20z`（第 20 批次，总作品数 `304 -> 320`）
- 配额核验：16 项全新作品（探索研发 `4` 项 `P01–P04`；公开可核验真实需求实用工具 `5` 项 `P05–P09`；原创交互/视觉/AI/系统体验 `7` 项 `P10–P16`），与历史 304 项零重复。

## P01–P04 探索研发项目（每项 ≥4 权威参照）

1. **P01 `fft-cooley-tukey-vs-bluestein-vs-dft-vs-scipy-bench--g20z--p01`** (F, 探索研发)
   - Cooley & Tukey (1965) — https://www.cs.jhu.edu/~misha/ReadingSeminar/Papers/Cooley65.pdf
   - Bluestein (1970) — https://www.semanticscholar.org/paper/A-linear-filtering-approach-to-the-computation-of-Bluestein/2d85353c0c3439664e8ae54c8e37c97110eee39c
   - SciPy `scipy.fft` — https://docs.scipy.org/doc/scipy/reference/fft.html
   - SciPy `scipy.fft.fft` — https://docs.scipy.org/doc/scipy/reference/generated/scipy.fft.fft.html
   - Frigo & Johnson (2005) FFTW3 — https://www.fftw.org/fftw-paper-ieee.pdf

2. **P02 `recommender-svd-vs-als-vs-itemknn-vs-bpr-lab--g20z--p02`** (E, 探索研发)
   - Hu, Koren & Volinsky (2008) — https://www.semanticscholar.org/paper/Collaborative-Filtering-for-Implicit-Feedback-Hu-Koren/184b7281a87ee16228b24716ca02b29519d52eb5
   - Rendle et al. (2009) BPR — https://arxiv.org/abs/1205.2618
   - Cremonesi, Koren & Turrin (2010) PureSVD — https://www.researchgate.net/publication/221141030_Performance_of_recommender_algorithms_on_top-N_recommendation_tasks
   - Sarwar et al. (2001) Item-Based CF — https://files.grouplens.org/papers/www10_sarwar.pdf

3. **P03 `planar-coloring-dsatur-vs-welsh-powell-vs-backtrack-bench--g20z--p03`** (G, 探索研发)
   - Brélaz (1979) DSATUR — https://www.semanticscholar.org/paper/New-methods-to-color-the-vertices-of-a-graph-Br%C3%A9laz/fbf8150f45d4358926e40f7005a2f493f39803ae
   - Welsh & Powell (1967) — https://academic.oup.com/comjnl/article-abstract/10/1/85/376064
   - Matula & Beck (1983) Smallest-Last — https://dblp.org/rec/journals/jacm/MatulaB83
   - NetworkX `greedy_color` — https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.coloring.greedy_color.html

4. **P04 `lp-simplex-vs-interior-point-vs-admm-bench--g20z--p04`** (F, 探索研发)
   - Dantzig (1963) *Linear Programming and Extensions* — https://www.rand.org/pubs/reports/R366.html
   - Mehrotra (1992) Predictor-Corrector IPM — https://epubs.siam.org/doi/10.1137/0802028
   - Boyd et al. (2011) ADMM — https://web.stanford.edu/~boyd/papers/pdf/admm_distr_stats.pdf
   - SciPy `linprog(method='highs')` — https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.linprog-highs.html
   - HiGHS Documentation — https://ergo-code.github.io/HiGHS/dev/

## P05–P09 公开可核验真实需求实用工具

5. **P05 `prometheus-yml-scrape-tls-auth-relabel-security-auditor--g20z--p05`** (C, 真实需求)
   - 需求证据：
     - https://github.com/advisories/GHSA-8rm2-7qqf-34qm
     - https://github.com/prometheus/prometheus/security/advisories/GHSA-wg65-39gg-5wfj
     - https://github.com/advisories/ghsa-597x-6fqq-75wr
     - https://www.cve.org/CVERecord?id=CVE-2026-42151
     - https://github.com/prometheus/prometheus/issues/12750
   - 官方参照：
     - https://prometheus.io/docs/prometheus/latest/configuration/configuration/
     - https://prometheus.io/docs/prometheus/latest/configuration/https/
     - https://prometheus.io/docs/guides/tls-encryption/
     - https://prometheus.io/docs/operating/security/

6. **P06 `vaultwarden-rocket-env-signup-admin-tls-security-auditor--g20z--p06`** (C, 真实需求)
   - 需求证据：
     - https://github.com/dani-garcia/vaultwarden/security/advisories/GHSA-69q9-v8p6-xvx3
     - https://nvd.nist.gov/vuln/detail/CVE-2026-43914
     - https://github.com/advisories/GHSA-w9f8-m526-h7fh
     - https://github.com/dani-garcia/vaultwarden/issues/3377
     - https://github.com/dani-garcia/vaultwarden/discussions/3458
   - 官方参照：
     - https://github.com/dani-garcia/vaultwarden/security/advisories
     - https://github.com/dani-garcia/vaultwarden/security
     - https://github.com/dani-garcia/vaultwarden/discussions/6466

7. **P07 `nextcloud-config-php-trusted-tls-auth-security-auditor--g20z--p07`** (C, 真实需求)
   - 需求证据：
     - https://github.com/nextcloud/security-advisories/security/advisories/GHSA-g8qc-xvwr-f684
     - https://hackerone.com/reports/3576823
     - https://nvd.nist.gov/vuln/detail/cve-2023-25162
     - https://github.com/nextcloud/server/issues/53637
   - 官方参照：
     - https://docs.nextcloud.com/server/stable/admin_manual/configuration_server/config_sample_php_parameters.html
     - https://docs.nextcloud.com/server/stable/admin_manual/configuration_server/reverse_proxy_configuration.html
     - https://github.com/nextcloud/security-advisories

8. **P08 `kong-conf-admin-api-tls-pg-plugins-security-auditor--g20z--p08`** (C, 真实需求)
   - 需求证据：
     - https://developer.konghq.com/support/security/security-advisory-cve-2026-49975/
     - https://github.com/advisories/GHSA-pp62-fqr3-cc65
     - https://developer.konghq.com/support/security/security-advisory-cve-2023-44487/
     - https://developer.konghq.com/support/security/
   - 官方参照：
     - https://developer.konghq.com/gateway/configuration/
     - https://developer.konghq.com/gateway/manage-kong-conf/
     - https://developer.konghq.com/gateway/secure-the-admin-api/
     - https://developer.konghq.com/admin-api/

9. **P09 `zabbix-server-conf-tls-db-scripts-security-auditor--g20z--p09`** (C, 真实需求)
   - 需求证据：
     - https://nvd.nist.gov/vuln/detail/CVE-2024-42327
     - https://support.zabbix.com/browse/ZBX-25623
     - https://www.cve.org/CVERecord?id=CVE-2024-36465
     - https://www.sentinelone.com/vulnerability-database/cve-2024-22120/
   - 官方参照：
     - https://www.zabbix.com/documentation/7.4/en/manual/appendix/config/zabbix_server
     - https://www.zabbix.com/documentation/7.4/en/manual/encryption
     - https://www.zabbix.com/documentation/7.0/en/manual/best_practices/security/access_control
     - https://www.zabbix.com/documentation/7.2/en/manual/best_practices/security

## P10–P16 原创交互/视觉/AI/系统体验项目

10. **P10 `billiards-sinai-stadium-ergodic-chaos-sandbox--g20z--p10`** (A, 原创体验)
    - https://projecteuclid.org/journals/communications-in-mathematical-physics/volume-65/issue-3/On-the-ergodic-properties-of-nowhere-dispersing-billiards/cmp/1103904878.full
    - https://www.mathnet.ru/eng/rm5322
    - http://www.scholarpedia.org/article/Dynamical_billiards
11. **P11 `akari-light-up-csp-solver-studio--g20z--p11`** (A, 原创体验)
    - https://www.nikoli.co.jp/en/puzzles/akari/
    - https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/lightup.html
    - https://www.jstage.jst.go.jp/article/transinf/advpub/0/advpub_2025FCP0003/_article
    - https://ceur-ws.org/Vol-589/paper01.pdf
12. **P12 `turing-morphogenesis-schnakenberg-pattern-loom--g20z--p12`** (B, 原创体验)
    - https://royalsocietypublishing.org/rstb/article/237/641/37/112910/The-chemical-basis-of-morphogenesis
    - https://pubmed.ncbi.nlm.nih.gov/537379/
    - https://cbeentjes.github.io/files/Ramblings/PatternFormationSchnakenberg.pdf
    - http://pcleon.if.ufrgs.br/pub/listas-sistdin/MurrayI.pdf
13. **P13 `catmull-clark-subdivision-mesh-inspector--g20z--p13`** (D, 原创体验)
    - https://www.semanticscholar.org/paper/Recursively-generated-B-spline-surfaces-on-meshes-Catmull-Clark/bf4637ae5bdd7f148d0138b8d37ffa58289b8cd6
    - https://www.dgp.toronto.edu/public_user/stam/reality/Research/pdf/sig98.pdf
    - https://www.opensubdiv.org/
    - https://github.com/pixaranimationstudios/opensubdiv
14. **P14 `mdp-value-vs-policy-iteration-contraction-sim--g20z--p14`** (E, 原创体验)
    - https://www.rand.org/pubs/papers/P1066.html
    - https://archive.org/details/dynamicprogrammi0000howa/mode/2up
    - https://www.wiley.com/en-us/shop/general-introductory-statistics/markov-decision-processes-discrete-stochastic-dynamic-programming-p-9781118625873
    - http://incompleteideas.net/book/the-book-2nd.html
15. **P15 `editor-buffer-piece-table-vs-rope-vs-gap-sim--g20z--p15`** (G, 原创体验)
    - https://www.cs.tufts.edu/comp/150FP/archive/hans-boehm/ropes.pdf
    - https://www.cs.unm.edu/~crowley/papers/sds.pdf
    - https://code.visualstudio.com/blogs/2018/03/23/text-buffer-reimplementation
16. **P16 `chacha20-poly1305-rfc8439-aead-sim--g20z--p16`** (G, 原创体验)
    - https://www.rfc-editor.org/info/rfc8439/
    - https://cr.yp.to/chacha/chacha-20080120.pdf
    - https://cr.yp.to/mac/poly1305-20050329.pdf
    - https://cr.yp.to/chacha.html
