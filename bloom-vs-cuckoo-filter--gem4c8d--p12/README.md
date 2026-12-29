# Probabilistic Membership Filter Lab (Bloom vs Counting Bloom vs Cuckoo) (`bloom-vs-cuckoo-filter--gem4c8d--p12`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P12` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `filter_lab.py` | **Independent Reviews**: `3`
- **Exploratory Official Verdict**: **`有条件成立`**

## Overview

Exploratory R&D comparison of from-scratch Bloom, Counting Bloom, and Cuckoo filters across target FPRs {2%, 0.5%, 0.1%}, measuring space efficiency, empirical FPR, deletion fidelity, and high-load/ghost-delete failure modes.

## References

- [Fan et al. (2014) Cuckoo Filter: Practically Better Than Bloom (CoNEXT)](https://www.cs.cmu.edu/~dga/papers/cuckoo-conext2014.pdf)
- [Bloom (1970) Space/Time Trade-offs in Hash Coding with Allowable Errors](https://dl.acm.org/doi/10.1145/362686.362692)
- [Kirsch & Mitzenmacher (2006) Less Hashing, Same Performance](https://www.eecs.harvard.edu/~michaelm/postscripts/tr-02-05.pdf)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: 3-Reviewer Verdict: 有条件成立. Cuckoo saves 73.55% theoretical space vs Counting Bloom at FPR=0.1% (15.21 vs 57.51 bpe) with 0 FN on valid deletes. Boundary caveats (Reviewers A/B/C): power-of-two rounding lowers load to 85.45%; insertion first fails at 97.29% load; duplicate inserts cap at 2b=8; ghost deletes of non-inserted keys cause 3.87% FN; CountingBloom uses theoretical 4-bit accounting vs 8-bit bytearray.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.

## Benchmark Visualization

![Benchmark](results/filter_benchmark.png)
