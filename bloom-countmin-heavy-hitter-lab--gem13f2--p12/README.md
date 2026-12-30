# Exploratory Lab: Streaming Heavy-Hitter Sketches (Count-Min vs CM-CU vs Space-Saving)

- **Project ID**: `bloom-countmin-heavy-hitter-lab--gem13f2--p12`
- **Batch**: `20261230-gem-13f2` (`P12`)
- **Category**: `E` — 探索研发与对照实验
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `3`

## Overview

12-seed Zipfian streaming heavy-hitter benchmark (N=50k, U=10k, s=1.1/1.4) comparing Count-Min, CM-CU, true-streaming CM-CU+Top-50 Heap, Space-Saving (2048 counters), and Space-Saving Equal-Byte-Budget (512 entries). CM-CU cuts s=1.1 error by 99.96% and Space-Saving hits 100.0% recall (99.83% under equal-byte budget). Official verdict: 有条件成立 (conditional on Zipf skew & memory-overhead accounting).

## Official Exploratory Verdict

- **Official Verdict**: `有条件成立` (unanimous across 3 independent reviewers)
- **Artifacts**: `results.json`, `benchmark_plot.png` (12 seeds, V3 verified)

![Benchmark Plot](benchmark_plot.png)

## How to Run

```bash
python3 heavy_hitter_lab.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `heavy_hitter_lab.py` and passed initial syntax/unit tests.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Preserved preregistered 2048-counter comparison while adding two V3 diagnostic arms: true-streaming CountMin_CU_Heap (99.67% recall with zero exact.keys() leakage) and SpaceSaving_EqualBytes (512 entries, 99.83% recall, 0.00017 rel err).

## References

- [Cormode, G. & Muthukrishnan, S. (2005) An Improved Data Stream Summary: The Count-Min Sketch — J. Algorithms](https://doi.org/10.1016/j.jalgor.2003.12.001)
- [Estan, C. & Varghese, G. (2002) New Directions in Traffic Measurement and Accounting (Conservative Update) — SIGCOMM](https://doi.org/10.1145/633025.633056)
- [Metwally, A., Agrawal, D. & El Abbadi, A. (2005) Efficient Computation of Frequent and Top-k Elements in Data Streams (Space-Saving) — ICDT](https://doi.org/10.1007/978-3-540-30570-5_27)
