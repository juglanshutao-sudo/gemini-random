# Cache Eviction Lab (LRU vs LFU vs 2Q under Scan Bursts & Hotspot Shift) (`P12`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `E`
- **Entrypoint**: `cache_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D study comparing LRU, LFU, and 2Q eviction policies under Zipf + periodic scan bursts and non-stationary shifting-hotspot workloads across 10 seeds.

## Exploratory R&D Verdict
- **Official Verdict**: `有条件成立`
- **3-Reviewer Audit Summary**: 3-Reviewer Verdict: 有条件成立. At cap=128, burst=180: 2Q-LRU=+7.37pp (44.65% vs 37.28%), LFU-LRU=+8.88pp (46.16%). Reviewer C's burst-length sweep showed both exceed >=8pp only in a narrow window (burst=128: +8.56pp / +10.08pp) and shrink at burst=32/256/512. Shifting hotspot: LRU 65.38% > LFU 56.84%, while 2Q 67.06% beats both (noting ghost_cap=cap metadata overhead).
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Verdict: 有条件成立. At cap=128, burst=180: 2Q-LRU=+7.37pp (44.65% vs 37.28%), LFU-LRU=+8.88pp (46.16%). Reviewer C's burst-length sweep showed both exceed >=8pp only in a narrow window (burst=128: +8.56pp / +10.08pp) and shrink at burst=32/256/512. Shifting hotspot: LRU 65.38% > LFU 56.84%, while 2Q 67.06% beats both (noting ghost_cap=cap metadata overhead).

## References
- [Johnson & Shasha (1994) 2Q: A Low Overhead High Performance Buffer Management Replacement Algorithm](https://www.vldb.org/conf/1994/P439.PDF)
- [Megiddo & Modha (2003) ARC: A Self-Tuning, Low Overhead Replacement Cache](https://www.usenix.org/legacy/events/fast03/tech/full_papers/megiddo/megiddo.pdf)
- [Einziger et al. (2017) TinyLFU: A Highly Efficient Cache Admission Policy](https://dl.acm.org/doi/10.1145/3149371)
