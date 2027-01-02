# Batch `20261230-g22b` Candidates, Demand Evidence & Reference Research

- **Batch ID**: `20261230-g22b` (Batch 22)
- **Date**: 2026-12-30
- **Quotas**: 16 total | 4 Exploration R&D (`P01`–`P04`) | 5 Real-Demand Practical Security Auditors (`P05`–`P09`) | 7 Interactive/Visual/AI/Systems (`P10`–`P16`)
- **Zero-Overlap Audit**: Verified against all 336 historical projects across Batches 1–21.

## P01–P04 Exploration R&D References
- **P01 (`max-cut-goemans-williamson-sdp-vs-greedy-vs-local-search-bench--g22b--p01`)**
  - Goemans & Williamson (1995) J. ACM: https://math.mit.edu/~goemans/PAPERS/maxcut-jacm.pdf
  - Burer & Monteiro (2003) Low-Rank SDP: https://optimization-online.org/wp-content/uploads/2001/03/296.pdf
  - Sahni & Gonzalez (1976) J. ACM: https://scispace.com/papers/p-complete-approximation-problems-3h4wl18d6m
  - NetworkX `one_exchange`: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.approximation.maxcut.one_exchange.html
- **P02 (`semi-supervised-label-propagation-vs-self-training-vs-laplacian-svm-lab--g22b--p02`)**
  - Zhu & Ghahramani (2002) Label Propagation: https://mlg.eng.cam.ac.uk/zoubin/papers/CMU-CALD-02-107.pdf
  - Zhou et al. (2003) Local and Global Consistency: https://proceedings.neurips.cc/paper/2506-learning-with-local-and-global-consistency.pdf
  - scikit-learn `LabelPropagation`: https://scikit-learn.org/stable/modules/generated/sklearn.semi_supervised.LabelPropagation.html
  - scikit-learn `LabelSpreading`: https://scikit-learn.org/stable/modules/generated/sklearn.semi_supervised.LabelSpreading.html
  - scikit-learn `SelfTrainingClassifier`: https://scikit-learn.org/stable/modules/generated/sklearn.semi_supervised.SelfTrainingClassifier.html
- **P03 (`edit-distance-wagner-fischer-vs-myers-vs-hirschberg-vs-ukkonen-bench--g22b--p03`)**
  - Wagner & Fischer (1974): https://www.semanticscholar.org/paper/The-String-to-String-Correction-Problem-Wagner-Fischer/455e1168304e0eb2909093d5ab9b5ec85cda5028
  - Hirschberg (1975): https://www.semanticscholar.org/paper/A-linear-space-algorithm-for-computing-maximal-Hirschberg/13ec7c133cb95913ea4f8d1413a41518b2bd9236
  - Ukkonen (1985): https://www.cs.helsinki.fi/u/ukkonen/InfCont85.PDF
  - Myers (1986) O(ND): https://www.janelia.org/publication/ond-difference-algorithm-and-its-variations
- **P04 (`derivative-free-nelder-mead-vs-powell-vs-cobyla-vs-de-bench--g22b--p04`)**
  - Nelder & Mead (1965): https://academic.oup.com/comjnl/article-abstract/7/4/308/354237
  - Powell (1964): https://academic.oup.com/comjnl/article-abstract/7/2/155/335330
  - Powell (1994) COBYLA: https://colab.ws/articles/10.1007%2F978-94-015-8330-5_4
  - Storn & Price (1997) DE: https://www.metabolic-economics.de/pages/seminar_theoretische_biologie_2007/literatur/schaber/Storn1997JGlobOpt11.pdf
  - SciPy `minimize`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.minimize.html
  - SciPy `differential_evolution`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.differential_evolution.html

## P05–P09 Real-Demand Security Auditors (Demand Evidence + Official Docs)
- **P05 (`portainer-compose-env-socket-tls-auth-security-auditor--g22b--p05`)**
  - Demand: https://github.com/advisories/GHSA-5fxq-qcf3-244w | https://github.com/advisories/GHSA-588v-59vc-3xh9 | https://github.com/advisories/GHSA-x626-fcwx-f5pc | https://github.com/advisories/GHSA-xgxf-49p8-rqqp
  - Docs: https://docs.portainer.io/start/install-ce/server/docker/linux | https://docs.portainer.io/advanced/cli | https://docs.portainer.io/advanced/db-encryption | https://docs.portainer.io/admin/settings/general
- **P06 (`authentik-env-secret-cookie-ldap-tls-security-auditor--g22b--p06`)**
  - Demand: https://github.com/advisories/GHSA-f25x-j567-ffxh | https://github.com/goauthentik/authentik/security/advisories/GHSA-fj56-5763-j8pp | https://github.com/goauthentik/authentik/security/advisories/GHSA-hp5v-fgcf-jhrh | https://github.com/goauthentik/authentik/security/advisories/GHSA-jw8g-8f5p-9pwm
  - Docs: https://docs.goauthentik.io/install-config/configuration/ | https://docs.goauthentik.io/install-config/automated-install/ | https://docs.goauthentik.io/install-config/reverse-proxy/ | https://docs.goauthentik.io/troubleshooting/csrf/
- **P07 (`metabase-env-secret-jdbc-tls-embed-security-auditor--g22b--p07`)**
  - Demand: https://vulnerability.circl.lu/vuln/CVE-2023-38646 | https://www.ox.security/blog/3-years-later-cve-2023-38646-still-haunts-thousands-of-metabase-deployments/ | https://www.jpcert.or.jp/at/2026/at260023.html | https://www.shadowserver.org/what-we-do/network-reporting/vulnerable-http-report/
  - Docs: https://www.metabase.com/docs/latest/configuring-metabase/environment-variables | https://www.metabase.com/docs/latest/configuring-metabase/config-file | https://www.metabase.com/docs/latest/databases/encrypting-details-at-rest | https://www.metabase.com/docs/latest/installation-and-operation/security-best-practices-self-hosting
- **P08 (`ollama-env-host-origins-auth-tls-security-auditor--g22b--p08`)**
  - Demand: https://github.com/advisories/GHSA-8hqg-whrw-pv92 | https://github.com/advisories/GHSA-fr42-jr2w-mx59 | https://github.com/advisories/GHSA-9hhj-2jwx-r87p | https://nsfocusglobal.com/ollama-unauthorized-access-vulnerability-due-to-misconfiguration-cnvd-2025-04094/ | https://www.sans.org/blog/your-local-ai-server-is-not-local-finding-exposed-ollama-hosts-without-crossing-line
  - Docs: https://docs.ollama.com/faq | https://docs.ollama.com/docker | https://docs.ollama.com/api/introduction | https://docs.ollama.com/cloud/api
- **P09 (`home-assistant-configuration-yaml-http-proxy-auth-security-auditor--g22b--p09`)**
  - Demand: https://github.com/advisories/GHSA-5hxg-r395-fqxx | https://github.com/advisories/GHSA-4ghv-53cq-7wp3 | https://github.com/advisories/GHSA-pp3g-xmm4-5cw9 | https://github.com/advisories/GHSA-x84v-g949-293w | https://www.home-assistant.io/security/
  - Docs: https://www.home-assistant.io/integrations/http/ | https://www.home-assistant.io/docs/authentication/providers/ | https://www.home-assistant.io/docs/authentication/multi-factor-auth/ | https://www.home-assistant.io/docs/configuration/securing/

## P10–P16 Interactive / Visual / AI / Systems References
- **P10 (`coupled-kuramoto-phase-oscillator-sync-sandbox--g22b--p10`)**: https://cir.nii.ac.jp/crid/1361418518461244800 | https://www.stevenstrogatz.com/articles/from-kuramoto-to-crawford-exploring-the-onset-of-synchronization-in-populations-of-coupled-oscillators-pdf | https://scala.uc3m.es/publications_MANS/PDF/finalKura.pdf
- **P11 (`tents-and-trees-bipartite-csp-solver-studio--g22b--p11`)**: https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/tents.html | https://aztest.org/puzzles/tents/intro/ | https://arxiv.org/pdf/2104.15040 | https://en.wikipedia.org/wiki/Constraint_satisfaction_problem
- **P12 (`langton-ant-turmite-multi-rule-emergent-loom--g22b--p12`)**: https://arxiv.org/abs/math/9501233 | https://mathworld.wolfram.com/LangtonsAnt.html | https://en.wikipedia.org/wiki/Langton%27s_ant | https://en.wikipedia.org/wiki/Turmite
- **P13 (`ear-clipping-polygon-triangulation-inspector--g22b--p13`)**: https://digitalcommons.unl.edu/mathfacpub/54/ | https://www.geometrictools.com/Documentation/TriangulationByEarClipping.pdf | https://www.cambridge.org/core/books/computational-geometry-in-c/22A04E03A4BB10C382A1257F64477E1B | https://en.wikipedia.org/wiki/Two_ears_theorem
- **P14 (`naive-bayes-multinomial-vs-bernoulli-laplace-sim--g22b--p14`)**: https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf | https://people.csail.mit.edu/jrennie/papers/icml03-nb.pdf | https://scikit-learn.org/stable/modules/naive_bayes.html
- **P15 (`lfu-o1-doubly-linked-list-cache-engine--g22b--p15`)**: https://arxiv.org/abs/2110.11602 | https://arxiv.org/pdf/2110.11602 | https://en.wikipedia.org/wiki/Least_frequently_used
- **P16 (`sha3-keccak-fips202-shake-xof-sim--g22b--p16`)**: https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.202.pdf | https://csrc.nist.gov/pubs/fips/202/final | https://keccak.team/keccak.html | https://docs.python.org/3/library/hashlib.html
