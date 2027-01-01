# Order-Statistics Selection Scaling Lab: Timsort vs Last-Pivot / Med3 Quickselect vs BFPRT O(N)

**Batch**: `20270102-g52b` | **Slot**: `P02` | **Category**: `F` | **Status**: `V3`

## Overview
Pure-Python empirical study comparing Python Timsort+Index, 3-way Last-Pivot Quickselect, 3-way Median-of-3 Quickselect, and worst-case linear BFPRT Median-of-Medians across uniform random, sorted adversarial, and 8-value high-duplicate arrays.

## Key Result
At N=2000 on sorted adversarial input, Last-Pivot Quickselect degrades quadratically to 197.73 ms (750.75 comps/N), while Median-of-3 Quickselect runs in 0.775 ms (2.506 comps/N, 255x faster) and BFPRT holds O(N) at 3.251 ms (6.704 comps/N, 60.8x faster); C-implemented Timsort leads wall-time (0.401-0.764 ms) with comparisons honestly reported as N/A.

## Benchmark Visualization (V2 Verified)
![Benchmark Scaling Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- [C++ std::nth_element (Introselect)](https://en.cppreference.com/w/cpp/algorithm/nth_element) — *Gap*: C++ STL hides pivot pathology behind introselect fallback; our lab exposes exact comparison counts and adversarial O(N^2) blowup vs guaranteed linear BFPRT.
- [NumPy numpy.partition](https://numpy.org/doc/stable/reference/generated/numpy.partition.html) — *Gap*: NumPy executes compiled C introselect without instrumentation; our lab measures exact element comparisons across uniform, sorted, and high-duplicate workloads.
- [Blum, Floyd, Pratt, Rivest & Tarjan (1973) — Time Bounds for Selection](https://people.csail.mit.edu/rivest/pubs/BFPRT73.pdf) — *Gap*: Establishes the O(N) BFPRT upper bound; our lab quantifies its real constant-factor gap against Median-of-3 Quickselect and C Timsort.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + 48-row V2 benchmark + view_file visual check
- **Review Summary**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 removed synthetic Timsort comps_per_n=1.0 (now null/N/A), fixed exact comparison counting, added NaN/bool rejection, gc.disable() adaptive batching, and clean chart tick labels; visual check passed.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
