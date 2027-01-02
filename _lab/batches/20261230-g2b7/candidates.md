# Batch 20261230-g2b7 — Candidate Research, References & Demand Evidence

## Exploration R&D Projects (4/16, >=3 Independent Reviewers Each)
- **P01 (`kalman-vs-particle-tracking-bench--g2b7--p01`)**: EKF vs UKF vs Bootstrap SIR PF on bearings-only maneuvering target + bimodal range prior. Refs: `rlabbe/filterpy`, `dstl/Stone-Soup`, `nchopin/particles`.
- **P02 (`bpe-vs-unigram-tokenizer-lab--g2b7--p02`)**: Pure-Python BPE vs Unigram LM (EM + Viterbi) under controlled `▁` pre-tokenization. Refs: `google/sentencepiece`, `huggingface/tokenizers`, `karpathy/minbpe`.
- **P03 (`lockfree-ring-vs-lsm-compaction-sim--g2b7--p03`)**: LSM-Tree Size-Tiered vs Lazy Leveling vs RocksDB Hybrid vs Pure Leveled + Monkey optimal Bloom allocation. Refs: `meta/rocksdb`, `cockroachdb/pebble`, Monkey (SIGMOD '17) & Dostoevsky (SIGMOD '18).
- **P04 (`spectral-vs-fdm-burgers-shock-lab--g2b7--p04`)**: 1D Burgers' Equation Spectral (Raw & 2/3-Dealiased) vs Godunov & MUSCL-TVD (Minmod/Superbee) vs log-sum-exp Cole-Hopf exact. Refs: `dedalusProject/dedalus`, `clawpack/pyclaw`, `spectralDNS/shenfun`.

## Real-Demand Practical CLI Tools (5/16, Verified 2023–2026 GitHub Issues)
- **P05 (`dockerfile-layer-audit--g2b7--p05`)**: Refs `hadolint/hadolint`, `wagoodman/dive`, `goodwithtech/dockle`. Issues: `hadolint#1139` (2025-10-19), `dockle#282` (2025-08-13), `hadolint#1054` (2024-11-04), `dive#507` (2024-02-15).
- **P06 (`markdown-link-anchor-doctor--g2b7--p06`)**: Refs `lycheeverse/lychee`, `remarkjs/remark-validate-links`, `tcort/markdown-link-check`. Issues: `tea-fabrika#3448` (2026-12-07), `lychee#1838` (2025-09-05), `lychee#1709` (2025-05-21), `lychee#1457` (2024-06-24).
- **P07 (`json-schema-breaking-diff--g2b7--p07`)**: Refs `oasdiff/oasdiff`, `OpenAPITools/openapi-diff`, `getsentry/json-schema-diff`. Issues: `oasdiff#1361` (2026-10-28), `json-schema-org/community#984` (2026-01-29), `oasdiff#702` (2025-05-02), `oasdiff#555` (2024-06-04).
- **P08 (`nginx-access-log-forensics--g2b7--p08`)**: Refs `allinurl/goaccess`, `lebinh/ngxtop`, `tstack/lnav`. Issues: `goaccess#2891` (2025-10-23), `goaccess#2878` (2025-08-27), `goaccess#2798` (2025-03-07), `goaccess#2701` (2024-08-04), `ngxtop#108` (2024-03-14).
- **P09 (`ical-ics-tz-clash-auditor--g2b7--p09`)**: Refs `collective/icalendar`, `niccokunzmann/python-recurring-ical-events`, `pimutils/khal` & `vdirsyncer`. Issues: `icalendar#1735` (2026-08-29), `icalendar#844` (2025-05-16), `icalendar#780` (2025-02-13), `recurring-ical-events#163` (2024-08-20), `#148` (2024-07-07).

## Interactive Apps, Creative Tools, AI & Systems (7/16)
- **P10 (`waveguide-laser-prism--g2b7--p10`)**: Refs `ricktu288/ray-optics`, `stared/chromatron-oxide`, `ddietze/DOSSS`.
- **P11 (`thermal-bridge-truss-sim--g2b7--p11`)**: Refs `egeland/bridge-designer`, `anastruct/anaStruct`, `amandaghassaei/TrussOptimization2D`.
- **P12 (`reaction-diffusion-synth--g2b7--p12`)**: Refs Karl Sims RD Tool, `pmneila/jsexp`, `amandaghassaei/gpu-io`.
- **P13 (`palette-oklch-contrast-studio--g2b7--p13`)**: Refs `evilmartians/oklch-picker`, `danburzo/culori`, `Myndex/apca-w3`.
- **P14 (`prompt-eval-diff-harness--g2b7--p14`)**: Refs `promptfoo/promptfoo`, `UKGovernmentBEIS/inspect_ai`, `confident-ai/deepeval`.
- **P15 (`raytrace-bvh-cpu--g2b7--p15`)**: Refs `RayTracing/raytracing.github.io`, `mmp/pbrt-v4`, `jbikker/tinybvh`.
- **P16 (`mini-git-object-store--g2b7--p16`)**: Refs `thblt/write-yourself-a-git`, `rafifos/ugit`, `jelmer/dulwich` & `libgit2/libgit2`.
