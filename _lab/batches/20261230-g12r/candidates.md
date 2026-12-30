# Batch 20261230-g12r — Verified Candidates, References & Real-Demand Evidence

Generated on `2026-12-30` for **Gemini Random 自主研发实验室** (Batch 12, zero overlap with 176 prior projects in Batches 1–11).

## Exploration R&D Projects (P01–P04)

### P01: `gp-cholesky-vs-nystrom-vs-rff-regression-lab--g12r--p01`
- References:
  - Rasmussen & Williams (2006) *Gaussian Processes for Machine Learning*: https://gaussianprocess.org/gpml/
  - Williams & Seeger (2000) *Using the Nyström Method to Speed Up Kernel Machines*: https://proceedings.neurips.cc/paper/2000/hash/19de10adbaa1b2ee13f77f679fa1483a-Abstract.html
  - Rahimi & Recht (2007) *Random Features for Large-Scale Kernel Machines*: https://papers.nips.cc/paper/3182-random-features-for-large-scale-kernel-machines
  - `cornellius-gp/gpytorch`: https://github.com/cornellius-gp/gpytorch
  - `GPflow/GPflow`: https://github.com/GPflow/GPflow
  - scikit-learn GP Docs: https://scikit-learn.org/stable/modules/gaussian_process.html

### P02: `fedavg-vs-fedprox-vs-scaffold-noniid-lab--g12r--p02`
- References:
  - McMahan et al. (2017) *FedAvg*: https://proceedings.mlr.press/v54/mcmahan17a.html
  - Li et al. (2020) *FedProx*: https://arxiv.org/abs/1812.06127
  - Karimireddy et al. (2020) *SCAFFOLD*: https://proceedings.mlr.press/v119/karimireddy20a.html
  - `flwrlabs/flower`: https://github.com/flwrlabs/flower
  - `FedML-AI/FedML`: https://github.com/FedML-AI/FedML

### P03: `graph-sp-dijkstra-vs-bellmanford-vs-spfa-vs-astar-bench--g12r--p03`
- References:
  - Dijkstra (1959): https://ir.cwi.nl/pub/9256/9256D.pdf
  - Bellman (1958): https://www.cs.yale.edu/homes/lans/readings/routing/bellman-routing-1958.pdf
  - Hart, Nilsson & Raphael (1968) *A**: https://www.cs.auckland.ac.nz/courses/compsci709s2c/resources/Mike.d/astarNilsson.pdf
  - CP-Algorithms Dijkstra & Bellman-Ford/SPFA: https://cp-algorithms.com/graph/dijkstra.html · https://cp-algorithms.com/graph/bellman_ford.html
  - NetworkX Shortest Paths: https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html
  - Boost.Graph Overview: https://www.boost.org/latest/libs/graph/doc/html/graph/algorithms/shortest_paths/shortest_paths_overview.html

### P04: `survival-kaplanmeier-vs-cox-vs-weibull-aft-lab--g12r--p04`
- References:
  - Kaplan & Meier (1958): https://web.stanford.edu/~lutian/coursepdf/KMpaper.pdf
  - Cox (1972): https://jhanley.biostat.mcgill.ca/c626/cox_jrssB_1972_hi_res.pdf
  - Harrell et al. (1982) C-index: https://pubmed.ncbi.nlm.nih.gov/7069920/
  - Graf et al. (1999) Brier Score: https://pubmed.ncbi.nlm.nih.gov/10474158/
  - `CamDavidsonPilon/lifelines`: https://github.com/CamDavidsonPilon/lifelines
  - `sebp/scikit-survival`: https://github.com/sebp/scikit-survival

## Real-Demand Utility CLIs (P05–P09)

### P05: `rabbitmq-conf-security-ha-auditor--g12r--p05`
- References: https://www.rabbitmq.com/docs/production-checklist · https://www.rabbitmq.com/docs/ssl · https://www.rabbitmq.com/docs/access-control · https://www.rabbitmq.com/docs/quorum-queues · https://github.com/rabbitmq/rabbitmq-server/blob/main/deps/rabbit/docs/rabbitmq.conf.example
- Real-Demand Issues (2023–2026):
  - https://github.com/rabbitmq/rabbitmq-server/issues/16499
  - https://github.com/rabbitmq/rabbitmq-server/issues/14974
  - https://github.com/rabbitmq/rabbitmq-server/issues/14202
  - https://github.com/rabbitmq/rabbitmq-server/issues/12464
  - https://github.com/rabbitmq/rabbitmq-server/issues/10281

### P06: `kafka-server-properties-security-auditor--g12r--p06`
- References: https://kafka.apache.org/44/security/security-model/ · https://kafka.apache.org/28/security/encryption-and-authentication-using-ssl/ · https://github.com/conduktor/kafka-security-scanner · https://github.com/Netcracker/qubership-kafka-security
- Real-Demand Issues (2023–2026):
  - https://github.com/strimzi/strimzi-kafka-operator/issues/13166
  - https://github.com/strimzi/strimzi-kafka-operator/issues/12364
  - https://github.com/strimzi/strimzi-kafka-operator/issues/11854
  - https://github.com/strimzi/strimzi-kafka-operator/issues/11612
  - https://github.com/strimzi/strimzi-kafka-operator/issues/10153

### P07: `elasticsearch-yml-security-cluster-auditor--g12r--p07`
- References: https://www.elastic.co/guide/en/elasticsearch/reference/8.19/security-basic-setup.html · https://www.elastic.co/guide/en/elasticsearch/reference/8.19/bootstrap-checks-xpack.html · https://docs.opensearch.org/latest/security/configuration/tls/ · https://github.com/opensearch-project/security
- Real-Demand Issues (2023–2026):
  - https://github.com/elastic/elasticsearch/issues/112893
  - https://github.com/elastic/elasticsearch/issues/107040
  - https://github.com/elastic/elasticsearch/issues/96874
  - https://github.com/opensearch-project/security/issues/4780
  - https://github.com/opensearch-project/security/issues/4739

### P08: `vault-hcl-server-security-auditor--g12r--p08`
- References: https://developer.hashicorp.com/vault/docs/concepts/production-hardening · https://openbao.org/docs/configuration/ · https://openbao.org/docs/configuration/listener/tcp/ · https://openbao.org/docs/platform/k8s/helm/run/
- Real-Demand Issues (2023–2026):
  - https://github.com/hashicorp/vault/issues/32084
  - https://github.com/hashicorp/vault/issues/31634
  - https://github.com/hashicorp/vault/issues/29368
  - https://github.com/openbao/openbao/issues/4645
  - https://github.com/openbao/openbao/issues/2319

### P09: `keycloak-conf-auth-security-auditor--g12r--p09`
- References: https://www.keycloak.org/server/reverseproxy · https://www.keycloak.org/server/hostname · https://www.keycloak.org/server/haproxy-reencrypt · https://www.keycloak.org/securing-apps/oidc-layers
- Real-Demand Issues (2023–2026):
  - https://github.com/keycloak/keycloak/issues/52058
  - https://github.com/keycloak/keycloak/issues/43941
  - https://github.com/keycloak/keycloak/issues/41881
  - https://github.com/keycloak/keycloak/issues/30945
  - https://github.com/keycloak/keycloak/issues/30853

## Interactive, Visual, Creative, AI & Systems Projects (P10–P16)

- **P10** `pendulum-double-chaos-lyapunov-sandbox--g12r--p10`: https://www.myphysicslab.com/pendulum/double-pendulum-en.html · https://arxiv.org/pdf/chao-dyn/9406010 · https://www.semanticscholar.org/paper/Construction-of-higher-order-symplectic-integrators-Yoshida/2530b0f646813c87fd318d5831505c1676ded35c · https://github.com/skeeto/double-pendulum
- **P11** `slitherlink-loop-csp-solver-studio--g12r--p11`: https://www.semanticscholar.org/paper/On-the-NP-completeness-of-the-Slither-Link-Puzzle-Yato/4ec510eee1b76b2bfac1d2f7ca4e52ce30b50178 · https://globals.ieice.org/en_transactions/fundamentals/10.1587/e86-a_5_1052/_p · https://developers.google.com/optimization/cp/cp_solver · https://github.com/Omarr-Alkhatib/Slitherlink-Solver
- **P12** `hilbert-peano-spacefilling-curve-loom--g12r--p12`: https://webhomes.maths.ed.ac.uk/~v1ranick/papers/peano.pdf · https://cs.arizona.edu/~bkmoon/papers/tkde-hilbert.pdf · https://en.wikipedia.org/wiki/Space-filling_curve · https://github.com/galtay/hilbertcurve · https://github.com/Jsewill/morton
- **P13** `delaunay-bowyer-watson-mesh-studio--g12r--p13`: https://academic.oup.com/comjnl/article-pdf/24/2/162/967239/240162.pdf · https://academic.oup.com/comjnl/article-abstract/24/2/167/338200 · https://doc.cgal.org/latest/Triangulation_2/index.html · https://mapbox.github.io/delaunator/ · https://github.com/mapbox/delaunator
- **P14** `viterbi-vs-forward-backward-hmm-decoding-sim--g12r--p14`: https://www.cs.ubc.ca/~murphyk/Bayes/rabiner.pdf · https://cris.technion.ac.il/en/publications/error-bounds-for-convolutional-codes-and-an-asymptotically-optimu · https://github.com/hmmlearn/hmmlearn · https://hmmlearn.readthedocs.io/
- **P15** `merkle-patricia-vs-binary-merkle-proof-sim--g12r--p15`: https://people.eecs.berkeley.edu/~raluca/cs261-f15/readings/merkle.pdf · https://ethereum.org/developers/docs/data-structures-and-encoding/patricia-merkle-trie/ · https://ethereum.github.io/yellowpaper/paper.pdf · https://www.semanticscholar.org/paper/Efficient-Sparse-Merkle-Trees-Caching-Strategies-Dahlberg-Pulls/e15375dfab5ba22a40731640af79da571b9ab363 · https://github.com/celestiaorg/smt
- **P16** `huffman-vs-ans-tans-entropy-coding-sim--g12r--p16`: https://pzs.dstu.dp.ua/ComputerGraphics/ic/bibl/huffman.pdf · https://arxiv.org/abs/1311.2540 · https://web.stanford.edu/class/ee398a/handouts/papers/WittenACM87ArithmCoding.pdf · https://github.com/rygorous/ryg_rans
