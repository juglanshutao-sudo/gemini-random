# Batch 4 (`20261230-g4d2`) Candidate & Reference Ledger

All 16 slots are brand-new, with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), Batch 2 (`20261230-g2b7`), or Batch 3 (`20261230-g3c9`).

## Exploration R&D Projects (4 slots, >=3 independent reviewers each)

| Slot | Project | Verified Open-Source / Paper References (>=3) |
| :--- | :--- | :--- |
| P01 | `mcmc-hmc-vs-rwmh-funnel-lab--g4d2--p01` | [Neal (2011) arXiv:1206.1901](https://arxiv.org/abs/1206.1901), [Hoffman & Gelman (2014) JMLR](https://jmlr.org/papers/v15/hoffman14a.html), [pyro-ppl/numpyro](https://github.com/pyro-ppl/numpyro), [pymc-devs/pymc](https://github.com/pymc-devs/pymc) |
| P02 | `b-tree-vs-skiplist-vs-art-bench--g4d2--p02` | [Leis et al. (2013) ART PDF](https://db.in.tum.de/~leis/papers/ART.pdf), [Pugh (1990) Skip Lists PDF](https://homepage.divms.uiowa.edu/~ghosh/skip.pdf), [armon/libart](https://github.com/armon/libart), [tidwall/btree.h](https://github.com/tidwall/btree.h) |
| P03 | `lz77-vs-bwt-mtf-huffman-lab--g4d2--p03` | [Burrows & Wheeler (1994) PDF](https://www.cs.jhu.edu/~langmea/resources/burrows_wheeler.pdf), [Witten, Neal & Cleary (1987) PDF](https://web.stanford.edu/class/ee398a/handouts/papers/WittenACM87ArithmCoding.pdf), [madler/zlib](https://github.com/madler/zlib), [sourceware.org/bzip2](https://sourceware.org/bzip2/) |
| P04 | `adamw-vs-muon-vs-lbfgs-illcond-lab--g4d2--p04` | [Loshchilov & Hutter (2019) arXiv:1711.05101](https://arxiv.org/abs/1711.05101), [KellerJordan/muon](https://github.com/KellerJordan/muon), [Liu & Nocedal (1989) L-BFGS](https://www.semanticscholar.org/paper/On-the-limited-memory-BFGS-method-for-large-scale-Liu-Nocedal/1267fe36b5ece49a9d8f913eb67716a040bbcced), [google-deepmind/optax](https://github.com/google-deepmind/optax/blob/main/optax/_src/alias.py) |

## Real-Demand Practical CLI Tools (5 slots, verified 2023–2026 GitHub issues)

| Slot | Project | Verified References (>=3) | 2023–2026 Verified Issue Demand |
| :--- | :--- | :--- | :--- |
| P05 | `openapi-spec-breaking-auditor--g4d2--p05` | [oasdiff/oasdiff](https://github.com/oasdiff/oasdiff/issues/1325), [stoplightio/spectral](https://github.com/stoplightio/spectral/issues/2771), [Redocly/redocly-cli](https://github.com/Redocly/redocly-cli/issues/1546) | `oasdiff#1325` (Oct 2026), `spectral#2771` (Jan 2025), `redocly-cli#3611` (Dec 2026) |
| P06 | `pyproject-lock-drift-auditor--g4d2--p06` | [astral-sh/uv](https://github.com/astral-sh/uv/issues/14841), [pypa/pip-audit](https://github.com/pypa/pip-audit/issues/766), [python-poetry/poetry](https://github.com/python-poetry/poetry/issues/10356) | `uv#12372` (Mar 2025), `uv#14841` (Jul 2025), `pip-audit#766` (Apr 2024) |
| P07 | `k8s-manifest-pod-security-linter--g4d2--p07` | [stackrox/kube-linter](https://github.com/stackrox/kube-linter/issues/855), [aquasecurity/trivy](https://github.com/aquasecurity/trivy/issues/8210), [kyverno/kyverno](https://github.com/kyverno/kyverno/issues/10075) | `trivy#8210` (Jan 2025), `trivy#9329` (Aug 2025), `kube-linter#855` (Oct 2024) |
| P08 | `terraform-hcl-iam-blast-linter--g4d2--p08` | [terraform-linters/tflint](https://github.com/terraform-linters/tflint/issues/1929), [bridgecrewio/checkov](https://github.com/bridgecrewio/checkov/issues/5305), [aquasecurity/trivy](https://github.com/aquasecurity/trivy/issues/5040) | `checkov#5305` (Jul 2023 / Nov 2025), `trivy#5040` (Aug 2023), `tflint#1929` (Dec 2023 / 2025) |
| P09 | `systemd-unit-hardening-auditor--g4d2--p09` | [systemd/systemd](https://github.com/systemd/systemd/issues/45537), [CISOfy/lynis](https://github.com/CISOfy/lynis/issues/1574), [priv-kweihmann/systemdlint](https://github.com/priv-kweihmann/systemdlint) | `systemd#45537` (Dec 2026), `systemd#26994` (Mar 2023 / Aug 2025), `lynis#1574` (Nov 2024) |

## Interactive, Creative, AI & Systems Projects (7 slots)

| Slot | Project | Verified References (>=3) |
| :--- | :--- | :--- |
| P10 | `astar-jps-dstar-pathfinding-arena--g4d2--p10` | [qiao/PathFinding.js](https://github.com/qiao/PathFinding.js/), [Harabor & Grastien (2011) AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/7994), [Red Blob Games A*](https://www.redblobgames.com/pathfinding/a-star/introduction.html) |
| P11 | `wave-function-collapse-tile-studio--g4d2--p11` | [mxgmn/WaveFunctionCollapse](https://github.com/mxgmn/WaveFunctionCollapse), [BorisTheBrave/DeBroglie](https://github.com/BorisTheBrave/DeBroglie), [Oskar Stalberg WFC Talk](https://www.youtube.com/watch?v=0bcZb-SsnrA) |
| P12 | `l-system-botanical-fractal-loom--g4d2--p12` | [Algorithmic Beauty of Plants PDF](https://algorithmicbotany.org/papers/abop/abop.lowquality.pdf), [nylki/lindenmayer](https://github.com/nylki/lindenmayer), [Nature of Code Ch. 8](https://natureofcode.com/fractals/) |
| P13 | `bezier-easing-spring-motion-lab--g4d2--p13` | [gre/bezier-easing](https://github.com/gre/bezier-easing), [pmndrs/react-spring](https://github.com/pmndrs/react-spring), [motiondivision/motion](https://github.com/motiondivision/motion) |
| P14 | `bm25-rerank-calib-eval-lab--g4d2--p14` | [scikit-learn Calibration](https://scikit-learn.org/stable/modules/calibration.html), [Guo et al. (2017) arXiv:1706.04599](https://arxiv.org/abs/1706.04599), [AmenRa/ranx](https://github.com/AmenRa/ranx) |
| P15 | `chord-dht-consistent-hash-sim--g4d2--p15` | [Stoica et al. Chord PDF](https://www.cs.princeton.edu/courses/archive/spring14/cos461/papers/chord-ton.pdf), [Mirrokni et al. arXiv:1608.01350](https://arxiv.org/abs/1608.01350), [buraksezer/consistent](https://github.com/buraksezer/consistent) |
| P16 | `mvcc-ssi-transaction-anomaly-sim--g4d2--p16` | [Cahill (2009) SSI Thesis PDF](https://ses.library.usyd.edu.au/bitstream/handle/2123/5353/michael-cahill-2009-thesis.pdf), [Berenson et al. (1995) PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr-95-51.pdf), [ept/hermitage](https://github.com/ept/hermitage) |
