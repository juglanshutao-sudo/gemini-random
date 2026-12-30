# Exploratory Lab: Streaming Distinct-Count Sketches at 256-Byte Budget (HyperLogLog vs KMV vs Linear Counting)

- **Project ID**: `hyperloglog-vs-kmv-cardinality-lab--gem14a9--p12`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P12` | **Category**: `E (探索研发与对照实验)`
- **Entrypoint**: `cardinality_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`
- **Official Verdict (3 Independent Reviewers)**: `部分成立`

## Overview

12-seed single-pass streaming distinct-count benchmark at equal 256-byte memory (N=500 & N=50,000). At N=50,000, HLL achieves 4.17% error (67.35% lower than KMV's 12.77%) and Linear Counting saturates 100% of seeds, though its finite clamp m·ln(m)=15,615 caps relative error at 68.77% (<80% H1 threshold); at N=500, Linear Counting wins at 1.15% vs HLL-Raw 5.21% & KMV 15.95% (H2 passed). Official verdict: 部分成立.

## Benchmark Visualization

![Benchmark Plot](benchmark_plot.png)

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `cardinality_lab.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Replaced offline np.unique with genuine single-pass streaming StreamingHLL (256-byte bytearray), StreamingKMV (k=32 max-heap), and StreamingLinearCounting (256-byte bitset), verified duplicate invariance, and logged 100.0% LC saturation rate alongside the 68.77% clamped error; 3/3 unanimous verdict: 部分成立.

## Authoritative References

- [Flajolet, P. et al. (2007) HyperLogLog: the analysis of a near-optimal cardinality estimation algorithm — DMTCS](https://doi.org/10.46298/dmtcs.3545)
- [Bar-Yossef, Z. et al. (2002) Counting Distinct Elements in a Data Stream (KMV) — RANDOM](https://doi.org/10.1007/3-540-45726-7_1)
- [Whang, K.-Y., Vander-Zanden, B. T. & Taylor, H. M. (1990) A Linear-Time Probabilistic Counting Algorithm for Database Applications — ACM TODS](https://doi.org/10.1145/78922.78925)
