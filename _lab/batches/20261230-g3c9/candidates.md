# Batch 3 (`20261230-g3c9`) Candidate & Reference Ledger

All 16 slots are brand-new, with zero overlap against `codex-random`, Batch 1 (`20261230-g1a4`), or Batch 2 (`20261230-g2b7`).

## Exploration R&D Projects (4 slots, ≥3 independent reviewers each)

| Slot | Project | Verified Open-Source / Paper References (≥3) |
| :--- | :--- | :--- |
| P01 | `bandit-ucb-ts-nonstationary-lab--g3c9--p01` | [SMPyBandits](https://github.com/SMPyBandits/SMPyBandits/blob/master/NonStationaryBandits.md), [Garivier & Moulines arXiv:0805.3415](https://arxiv.org/abs/0805.3415), [Raj & Kalyani arXiv:1707.09727](https://arxiv.org/abs/1707.09727) |
| P02 | `bloom-vs-cuckoo-vs-xor-filter-bench--g3c9--p02` | [FastFilter/xorfilter](https://github.com/FastFilter/xorfilter), [efficient/cuckoofilter](https://github.com/efficient/cuckoofilter), [bits-and-blooms/bloom](https://github.com/bits-and-blooms/bloom) |
| P03 | `rk4-vs-verlet-symplectic-kepler-lab--g3c9--p03` | [hannorein/rebound](https://github.com/hannorein/rebound), [Hairer et al. Geometric Numerical Integration](https://hal.science/hal-04957214v1/file/hairer2003.pdf), [patrick-kidger/diffrax](https://github.com/patrick-kidger/diffrax) |
| P04 | `hnsw-vs-ivf-ann-recall-lab--g3c9--p04` | [facebookresearch/faiss Wiki](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes), [nmslib/hnswlib](https://github.com/nmslib/hnswlib), [erikbern/ann-benchmarks](https://github.com/erikbern/ann-benchmarks) |

## Real-Demand Practical CLI Tools (5 slots, verified 2023–2026 GitHub issues)

| Slot | Project | Verified References (≥3) | 2023–2026 Verified Issue Demand |
| :--- | :--- | :--- | :--- |
| P05 | `github-actions-workflow-auditor--g3c9--p05` | [rhysd/actionlint](https://github.com/rhysd/actionlint), [zizmorcore/zizmor](https://github.com/zizmorcore/zizmor), [suzuki-shunsuke/pinact](https://github.com/suzuki-shunsuke/pinact) | `actionlint#559` (Aug 2025), `actionlint#693` (Jun 2026), `zizmor#458` (Jan 2025) |
| P06 | `sql-migration-lock-risk-linter--g3c9--p06` | [sbdchd/squawk](https://github.com/sbdchd/squawk), [ankane/strong_migrations](https://github.com/ankane/strong_migrations), [sqlfluff/sqlfluff](https://github.com/sqlfluff/sqlfluff) | `squawk#331` (Dec 2023 / Nov 2025), `strong_migrations#300` (May 2025), `squawk#528` (Jun 2025) |
| P07 | `dotenv-secret-drift-guard--g3c9--p07` | [dotenv-linter](https://github.com/dotenv-linter/dotenv-linter/issues), [gitleaks](https://github.com/gitleaks/gitleaks), [trufflehog](https://github.com/trufflesecurity/trufflehog) | `gitleaks#2104` (May 2026), `trufflehog#3356` (Oct 2024), `trufflehog#4058` (Apr 2025) |
| P08 | `csv-schema-anomaly-profiler--g3c9--p08` | [jqnatividad/qsv](https://github.com/jqnatividad/qsv), [frictionless-py](https://github.com/frictionlessdata/frictionless-py), [wireservice/csvkit](https://github.com/wireservice/csvkit) | `qsv#1258` (Aug 2023), `frictionless-py#1754` (Aug 2025), `csvkit#1290` (Aug 2025) |
| P09 | `cron-schedule-collision-auditor--g3c9--p09` | [pallets-eco/croniter](https://github.com/pallets-eco/croniter), [robfig/cron](https://github.com/robfig/cron), [cuu508/cronsim](https://github.com/cuu508/cronsim) | `croniter#56` (Dec 2023), `croniter#191` (Oct 2025), `cronsim#9` (Nov 2026) |

## Interactive, Creative, AI & Systems Projects (7 slots)

| Slot | Project | Verified References (≥3) |
| :--- | :--- | :--- |
| P10 | `circuit-logic-gate-sandbox--g3c9--p10` | [hneemann/digital](https://github.com/hneemann/digital), [CircuitVerse](https://github.com/circuitverse/circuitverse), [logisim-evolution](https://github.com/logisim-evolution/logisim-evolution) |
| P11 | `boids-predator-ecosystem-sim--g3c9--p11` | [beneater/boids](https://github.com/beneater/boids), [Nature of Code Ch. 5](https://natureofcode.com/autonomous-agents/), [Flocking (Reynolds)](https://en.wikipedia.org/wiki/Flocking) |
| P12 | `euclidean-polyrhythm-sequencer--g3c9--p12` | [Toussaint 2005 PDF](https://cgm.cs.mcgill.ca/~godfried/publications/banff-extended.pdf), [Tone.js](https://github.com/tonejs/tone.js/), [tidalcycles/strudel](https://github.com/tidalcycles/strudel) |
| P13 | `svg-voronoi-stipple-studio--g3c9--p13` | [d3-delaunay](https://github.com/d3/d3-delaunay), [Bostock Voronoi Stippling](https://observablehq.com/@mbostock/voronoi-stippling), [evil-mad/stipplegen](https://github.com/evil-mad/stipplegen) |
| P14 | `rag-chunking-retrieval-bench--g3c9--p14` | [dorianbrown/rank_bm25](https://github.com/dorianbrown/rank_bm25), [beir-cellar/beir](https://github.com/beir-cellar/beir), [run-llama/llama_index](https://github.com/run-llama/llama_index) |
| P15 | `software-rasterizer-zbuf-cpu--g3c9--p15` | [ssloy/tinyrenderer](https://github.com/ssloy/tinyrenderer), [zauonlok/renderer](https://github.com/zauonlok/renderer), [Scratchapixel](https://www.scratchapixel.com/lessons/3d-basic-rendering/rasterization-practical-implementation//perspective-correct-interpolation-vertex-attributes.html) |
| P16 | `raft-consensus-partition-sim--g3c9--p16` | [Ongaro & Ousterhout Raft PDF](https://raft.github.io/raft.pdf), [hashicorp/raft](https://github.com/hashicorp/raft), [etcd-io/raft](https://github.com/etcd-io/raft) |
