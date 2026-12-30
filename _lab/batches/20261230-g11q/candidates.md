# Batch 20261230-g11q — Verified Candidates, References & Real-Demand Evidence

Generated on `2026-12-30` for **Gemini Random 自主研发实验室** (Batch 11, zero overlap with 160 prior projects in Batches 1–10).

## Exploration R&D Projects (P01–P04)

### P01: `ot-sinkhorn-vs-emd-vs-sliced-wasserstein-lab--g11q--p01`
- References:
  - Cuturi (2013) *Sinkhorn Distances*: https://arxiv.org/abs/1306.0895
  - Bonneel et al. (2015) *Sliced and Radon Wasserstein Barycenters*: https://www.semanticscholar.org/paper/Sliced-and-Radon-Wasserstein-Barycenters-of-Bonneel-Rabin/d60efe595605a9fcc41f7b705d46b27b0caccbce
  - Peyré & Cuturi (2018) *Computational Optimal Transport*: https://arxiv.org/abs/1803.00567
  - `PythonOT/POT`: https://github.com/PythonOT/POT
  - `ott-jax/ott`: https://github.com/ott-jax/ott

### P02: `ssm-mamba-vs-linear-attn-vs-softmax-copy-lab--g11q--p02`
- References:
  - Gu & Dao (2023) *Mamba*: https://arxiv.org/abs/2312.00752
  - Katharopoulos et al. (2020) *Linear Transformers*: https://arxiv.org/abs/2006.16236
  - Gu et al. (2022) *S4D*: https://arxiv.org/abs/2206.11893
  - `state-spaces/mamba`: https://github.com/state-spaces/mamba
  - Arora et al. (2023) *Zoology*: https://arxiv.org/abs/2312.04927

### P03: `union-find-dsu-vs-link-cut-vs-bfs-connectivity-bench--g11q--p03`
- References:
  - Tarjan (1975) *Set Union*: https://collaborate.princeton.edu/en/publications/efficiency-of-a-good-but-not-linear-set-union-algorithm/
  - Sleator & Tarjan (1983) *Dynamic Trees*: https://collaborate.princeton.edu/en/publications/a-data-structure-for-dynamic-trees/
  - Holm, de Lichtenberg & Thorup (2001) *Fully-Dynamic Connectivity*: https://u.cs.biu.ac.il/~liamr/p723-holm.pdf
  - CP-Algorithms *Disjoint Set Union*: https://cp-algorithms.com/data_structures/disjoint_set_union.html
  - MIT 6.851 Lecture 19 *Dynamic Graphs & Link-Cut Trees*: https://ocw.mit.edu/courses/6-851-advanced-data-structures-spring-2012/c69a336f8193184287cb335bd5ed25f7_MIT6_851S12_L19.pdf

### P04: `anomaly-iforest-vs-lof-vs-ocsvm-vs-mahalanobis-lab--g11q--p04`
- References:
  - Liu, Ting & Zhou (2008) *Isolation Forest*: https://www.semanticscholar.org/paper/Isolation-Forest-Liu-Ting/00a1077d298f2917d764eb729ab1bc86af3bd241
  - Breunig et al. (2000) *LOF*: https://www.semanticscholar.org/paper/LOF%3A-identifying-density-based-local-outliers-Breunig-Kriegel/a7c828184693a453a6c2867dee233ed054b2012e
  - Schölkopf et al. (1999/2001) *One-Class SVM*: https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr-99-87.pdf
  - `yzhao062/pyod`: https://github.com/yzhao062/pyod
  - scikit-learn *Novelty and Outlier Detection*: https://scikit-learn.org/stable/modules/outlier_detection.html
  - Han et al. (2022) *ADBench*: https://arxiv.org/abs/2206.09426

## Real-Demand Utility CLIs (P05–P09)

### P05: `ansible-playbook-security-idempotency-auditor--g11q--p05`
- References: https://docs.ansible.com/projects/lint/rules/no-log-password/ · https://docs.ansible.com/projects/lint/usage/ · https://ansible.readthedocs.io/projects/lint/rules/ · https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_secret_masking.html
- Real-Demand Issues (2024–2025):
  - https://github.com/ansible/ansible-lint/issues/4540
  - https://github.com/ansible/ansible-lint/issues/4493
  - https://github.com/ansible/ansible-lint/issues/4386
  - https://github.com/ansible/ansible/issues/83323

### P06: `mosquitto-mqtt-broker-security-auditor--g11q--p06`
- References: https://mosquitto.org/man/mosquitto-conf-5.html · https://mosquitto.org/documentation/authentication-methods/ · https://mosquitto.org/man/mosquitto-tls-7.html · https://github.com/owlsecx/OMqttX
- Real-Demand Issues (2025–2026):
  - https://github.com/eclipse-mosquitto/mosquitto/issues/3850
  - https://github.com/eclipse-mosquitto/mosquitto/issues/3475
  - https://github.com/eclipse-mosquitto/mosquitto/issues/3455
  - https://github.com/eclipse-mosquitto/mosquitto/issues/3330

### P07: `mongodb-mongod-conf-security-auditor--g11q--p07`
- References: https://www.mongodb.com/docs/manual/administration/security-checklist/ · https://www.mongodb.com/docs/manual/core/tls/configure-server-tls-tutorial/ · https://www.mongodb.com/docs/manual/tutorial/configure-ssl/
- Real-Demand Issues (2023–2026):
  - https://github.com/docker-library/mongo/issues/758
  - https://github.com/docker-library/mongo/issues/739
  - https://github.com/bitnami/containers/issues/50109
  - https://github.com/bitnami/containers/issues/39465
  - https://github.com/bitnami/containers/issues/32663

### P08: `mysql-my-cnf-security-hardening-auditor--g11q--p08`
- References: https://dev.mysql.com/doc/refman/9.6/en/load-data-local-security.html · https://dev.mysql.com/doc/refman/8.1/en/security-options.html · https://mariadb.com/docs/server/security/securing-mariadb · https://github.com/dev-sec/ansible-collection-hardening
- Real-Demand Issues (2023–2025):
  - https://github.com/docker-library/mysql/issues/1131
  - https://github.com/bitnami/containers/issues/71303
  - https://github.com/docker-library/mysql/issues/1059
  - https://github.com/dev-sec/ansible-collection-hardening/issues/643
  - https://github.com/docker-library/mysql/issues/949

### P09: `grafana-ini-auth-security-auditor--g11q--p09`
- References: https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/ · https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/ · https://grafana.com/docs/grafana/latest/administration/plugin-management/plugin-sign/
- Real-Demand Issues (2023–2025):
  - https://github.com/grafana/grafana/issues/101836
  - https://github.com/grafana/grafana/issues/93455
  - https://github.com/grafana/grafana/issues/91670
  - https://github.com/grafana/grafana/issues/76780
  - https://github.com/grafana/grafana/issues/76609
  - https://github.com/grafana/grafana/issues/62737

## Interactive, Creative, AI & Systems Projects (P10–P16)

- **P10** `optics-thin-lens-ray-bench-sandbox--g11q--p10`: https://github.com/ricktu288/ray-optics · https://en.wikipedia.org/wiki/Snell%27s_law · https://en.wikipedia.org/wiki/Cauchy%27s_equation · https://en.wikipedia.org/wiki/Thin_lens
- **P11** `kakuro-cross-sum-csp-solver-studio--g11q--p11`: https://www.semanticscholar.org/paper/The-Computational-Complexity-of-the-Kakuro-Puzzle%2C-Ruepp-Holzer/aba9d2d8d7b540459a688ab2f108199e057e7785 · https://academic.timwylie.com/17CSCI4341/sudoku.pdf · https://github.com/efsiatras/kakuro-csp-model-solver · https://github.com/prathamnagpure/Kakuro-Solver · https://en.wikipedia.org/wiki/Kakuro
- **P12** `hyperbolic-poincare-disk-tiling-loom--g11q--p12`: https://www.math-art.eu/Documents/pdfs/Dunham.pdf · https://arxiv.org/html/2309.10844v3 · https://github.com/looeee/hyperbolic-tiling · https://github.com/cduck/hyperbolic · https://en.wikipedia.org/wiki/Poincar%C3%A9_disk_model
- **P13** `font-glyph-sdf-bezier-outline-studio--g11q--p13`: https://steamcdn-a.akamaihd.net/apps/valve/2007/SIGGRAPH2007_AlphaTestedMagnification.pdf · https://github.com/chlumsky/msdfgen · https://cs.brown.edu/people/pfelzens/papers/dt-final.pdf · https://theoryofcomputing.org/articles/v008a019/
- **P14** `diffusion-ddpm-vs-ddim-2d-schedule-sim--g11q--p14`: https://arxiv.org/abs/2006.11239 · https://arxiv.org/abs/2102.09672 · https://arxiv.org/abs/2010.02502
- **P15** `consistent-hash-maglev-vs-jump-vs-ring-sim--g11q--p15`: https://www.cs.princeton.edu/courses/archive/fall09/cos518/papers/chash.pdf · https://arxiv.org/abs/1406.2294 · https://www.usenix.org/conference/nsdi16/technical-sessions/presentation/eisenbud · https://files.usenix.org/s3fs-public/cdn/nsdi16-paper-eisenbud.pdf
- **P16** `lzw-vs-lz4-block-compression-sim--g11q--p16`: https://www.semanticscholar.org/paper/A-Technique-for-High-Performance-Data-Compression-Welch/15957c2a8dc85e5066e393da9ab70883876521ea · https://www.loc.gov/preservation/digital/formats/fdd/fdd000135.shtml · https://github.com/lz4/lz4 · https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md
