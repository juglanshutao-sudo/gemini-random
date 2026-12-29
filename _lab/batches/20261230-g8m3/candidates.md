# Batch 20261230-g8m3 — Verified Candidates, References & Real-Demand Evidence

Generated on `2026-12-30` for **Gemini Random 自主研发实验室** (Batch 8, zero overlap with 112 prior projects in Batches 1–7).

## Exploration R&D Projects (P01–P04)

### P01: `svd-vs-rsvd-vs-nystrom-lowrank-lab--g8m3--p01`
- References:
  - Halko, Martinsson, Tropp (2011) *Finding structure with randomness*: https://arxiv.org/abs/0909.4061
  - Musco & Musco (2017) *Recursive Sampling for the Nyström Method*: https://arxiv.org/abs/1605.07583
  - Drineas & Mahoney (2005, JMLR) *On the Nyström Method*: https://jmlr.org/papers/v6/drineas05a.html
  - Tropp et al. (2016) *Practical sketching algorithms*: https://arxiv.org/abs/1609.00048
  - scikit-learn `TruncatedSVD`: https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/decomposition/_truncated_svd.py
- Gap focus: QR-stabilized power iterations (`q=0,1,2`), PSD vs coherent spiked spectrum failure of Uniform Nyström, accuracy-vs-runtime Pareto frontier.

### P02: `prune-magnitude-vs-wanda-vs-sparsegpt-lab--g8m3--p02`
- References:
  - Sun et al. (ICLR 2024) *Wanda*: https://arxiv.org/abs/2306.11695 · https://github.com/locuslab/wanda
  - Frantar & Alistarh (ICML 2023) *SparseGPT*: https://arxiv.org/abs/2301.00774 · https://github.com/IST-DASLab/sparsegpt
  - Mishra et al. (2021) NVIDIA 2:4 Structured Sparsity: https://arxiv.org/pdf/2104.08378
  - Qin (2026) *Is 2:4 Sparsity Still Worth It?*: https://arxiv.org/abs/2610.28947
  - Princeton `llm-pruning-collection`: https://github.com/zlab-princeton/llm-pruning-collection
- Gap focus: Held-out evaluation separating calibration overfitting from true reconstruction, outlier-channel vs AR(1) correlated-outlier regimes, 50% unstructured vs 2:4 semi-structured comparison.

### P03: `alloc-bump-vs-freelist-vs-buddy-vs-slab-bench--g8m3--p03`
- References:
  - Wilson et al. (1995) *Dynamic Storage Allocation*: https://users.cs.northwestern.edu/~pdinda/ics-s05/doc/dsa.pdf
  - Bonwick (USENIX 1994) *The Slab Allocator*: https://www.usenix.org/conference/usenix-summer-1994-technical-conference/slab-allocator-object-caching-kernel
  - Berger `Hoard` benchmarks: https://github.com/emeryberger/Hoard/blob/master/benchmarks/README
  - Microsoft `mimalloc`: https://github.com/microsoft/mimalloc
- Gap focus: Separate internal vs external fragmentation tracking, adversarial sawtooth OOM stress test, p50/p99 algorithmic step latency.

### P04: `rl-qlearning-vs-doubleq-vs-sarsa-cliff-lab--g8m3--p04`
- References:
  - Watkins & Dayan (1992) *Q-Learning*: http://www.gatsby.ucl.ac.uk/~dayan/papers/wd92.html
  - van Hasselt (NeurIPS 2010) *Double Q-learning*: https://proceedings.neurips.cc/paper/3964-double-q-learning.pdf
  - van Seijen et al. (2009) *Expected Sarsa*: https://www.microsoft.com/en-us/research/publication/theoretical-empirical-analysis-expected-sarsa/?lang=ko-kr
  - Gymnasium `CliffWalking-v1`: https://gymnasium.farama.org/environments/toy_text/cliff_walking/ · https://github.com/Farama-Foundation/Gymnasium/blob/main/gymnasium/envs/toy_text/cliffwalking.py
- Gap focus: Joint evaluation of risk-sensitivity (CliffWalk online return & cliff falls) and maximization bias (Sutton & Barto Example 6.7) across 20 seeds.

## Real-Demand Utility CLIs (P05–P09)

### P05: `apache-httpd-vhost-security-auditor--g8m3--p05`
- References: https://github.com/nmwafa/cis-audit/blob/main/cis_apache_2.4.sh · https://github.com/nikhil1232/apache-http-server-2.4-cis-benchmark-script · https://github.com/sibersan/apache_audit_cve-2026-23918 · https://github.com/dev-sec/ansible-collection-hardening
- Real-Demand Issues (2023–2026):
  - https://github.com/certbot/certbot/issues/10524 (2025-12-16)
  - https://github.com/certbot/certbot/issues/9695 (2023-05-11)
  - https://github.com/owasp-modsecurity/ModSecurity/issues/3509 (2026-03-10)
  - https://github.com/owasp-modsecurity/ModSecurity/issues/2873 (2023-02-10)
  - https://github.com/docker-library/httpd/issues/281 (2026-05-05)

### P06: `gitlab-ci-pipeline-security-auditor--g8m3--p06`
- References: https://github.com/glsec/glsec · https://github.com/Jo-Jo98/ciguard · https://github.com/cyfinoid/cicd-audit-rules
- Real-Demand Issues (2024–2026):
  - https://github.com/glsec/glsec/issues/1580 (2026-12-05)
  - https://github.com/aws-samples/sample-eks-nitro-sandbox/issues/25 (2026-10-16)
  - https://github.com/firecow/gitlab-ci-local/issues/1642 (2025-09-15)
  - https://github.com/bridgecrewio/checkov/issues/6711 (2024-09-09)

### P07: `eslint-flat-config-migration-auditor--g8m3--p07`
- References: https://github.com/eslint/eslint/blob/main/docs/src/use/configure/migration-guide.md · https://github.com/eslint/rewrite/blob/main/packages/config-helpers/README.md · https://tech.codmon.com/entry/2025/08/07/155156
- Real-Demand Issues (2023–2026):
  - https://github.com/aws-amplify/amplify-backend/issues/3407 (2026-12-24)
  - https://github.com/eslint/eslint/issues/20442 (2026-01-19)
  - https://github.com/eslint/eslint/issues/18926 (2024-09-19)
  - https://github.com/eslint/eslint/issues/17831 (2023-12-08)
  - https://github.com/eslint/eslint/issues/17822 (2023-12-05)

### P08: `aws-s3-bucket-policy-public-auditor--g8m3--p08`
- References: https://github.com/TocConsulting/s3-security-scanner · https://github.com/prowler-cloud/prowler · https://github.com/scalefactory/s3audit-ts · https://github.com/andywirv/aws-s3-audit
- Real-Demand Issues (2023–2026):
  - https://github.com/prowler-cloud/prowler/issues/13080 (2026-10-17)
  - https://github.com/prowler-cloud/prowler/issues/4257 (2024-06-17)
  - https://github.com/aquasecurity/trivy/issues/7239 (2024-07-26)
  - https://github.com/bridgecrewio/checkov/issues/4884 (2023-04-11)

### P09: `go-mod-sum-supplychain-auditor--g8m3--p09`
- References: https://github.com/unidoc/unisupply · https://github.com/golang/vuln · https://github.com/google/osv-scanner · https://github.com/jlevy/supply-chain-hardening/blob/main/guidelines/hardening-go.md
- Real-Demand Issues (2024–2026):
  - https://github.com/golang/go/issues/79070 (2026-04-30, CVE-2026-42501)
  - https://github.com/golang/go/issues/81834 (2026-09-28)
  - https://github.com/golang/go/issues/76485 (2025-11-26)
  - https://github.com/golang/go/issues/68669 (2024-07-30)
  - https://github.com/google/osv-scanner/issues/1443 (2024-12-12)

## Interactive, Creative, AI & Systems Projects (P10–P16)

- **P10** `rigidbody-2d-sat-collision-sandbox--g8m3--p10`: https://github.com/kaan0d/impulse · https://github.com/erincatto/box2d-lite · https://github.com/liabru/matter-js · https://github.com/jahan-addison/pulse2d/blob/master/pulse2d/graphics/readme.md
- **P11** `minesweeper-sat-probability-studio--g8m3--p11`: https://github.com/aijobclub/minesweeper-solver · https://github.com/DavidNHill/Minesweeper · https://github.com/Josef37/minesweeper · https://github.com/kkew3/sat-minesweeper
- **P12** `spirograph-hypotrochoid-guilloche-loom--g8m3--p12`: https://github.com/prabinpebam/guilloche · https://github.com/Khongchai/web-spirograph · https://github.com/notpeter/spiroj · https://github.com/seedcode/SpirographN
- **P13** `midi-chord-voicing-arp-studio--g8m3--p13`: https://github.com/tonaljs/tonal · https://github.com/grimmdude/MidiWriterJS · https://github.com/metayeti/MIDIFileWriter.js/ · https://github.com/Tonejs/Midi
- **P14** `beam-search-vs-nucleus-contrastive-sim--g8m3--p14`: https://github.com/yxuansu/SimCTG · https://github.com/menhguin/minp_paper · https://github.com/davidheineman/decoding-vizualizer · https://github.com/YecanLee/Decoding-Decoded
- **P15** `paxos-multi-leader-lease-sim--g8m3--p15`: https://github.com/jivimberg/paxos-playground · https://github.com/Xinrea/paxos-simulator · https://github.com/efficient/epaxos · https://github.com/Alpha-Park/genpark-multi-paxos-distributed-consensus-state-machine-skill
- **P16** `gc-mark-sweep-vs-copying-vs-tri-color-sim--g8m3--p16`: https://github.com/kenfox/gc-viz · https://github.com/nineonine/gcviz · https://github.com/zig-utils/zig-gc · https://github.com/rrozansk/Cheney-GC · https://github.com/munificent/mark-sweep
