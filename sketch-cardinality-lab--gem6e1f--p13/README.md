# Streaming Sketch Lab (HyperLogLog vs KMV & CMS vs Conservative Update) (`P13`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `E`
- **Entrypoint**: `sketch_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D benchmark evaluating from-scratch HyperLogLog RMSE vs theoretical 1.04/sqrt(m) across p in {6,8,10} and Count-Min Sketch Conservative Update overestimation reduction on Zipfian & Uniform streams.

## Exploratory R&D Verdict
- **Official Verdict**: `部分成立`
- **3-Reviewer Audit Summary**: 3-Reviewer Verdict: 部分成立. H2 (CMS-CU >=40% error reduction) holds strongly on both Zipf (47.29%-60.68%, w=256: 53.22%) and Uniform (49.71%-60.50%). H1 (HLL RMSE <=1.3x theory at N=25,000): 30-seed audit shows p=8 (7.07%, 1.09x) and p=10 (3.31%, 1.02x) pass, while p=6 (17.01%, 1.31x; 10-seed 21.08%) exceeds 1.3x; small-range Linear Counting (N=100) triggers 30/30. V3 synced docstring N=25,000.
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Verdict: 部分成立. H2 (CMS-CU >=40% error reduction) holds strongly on both Zipf (47.29%-60.68%, w=256: 53.22%) and Uniform (49.71%-60.50%). H1 (HLL RMSE <=1.3x theory at N=25,000): 30-seed audit shows p=8 (7.07%, 1.09x) and p=10 (3.31%, 1.02x) pass, while p=6 (17.01%, 1.31x; 10-seed 21.08%) exceeds 1.3x; small-range Linear Counting (N=100) triggers 30/30. V3 synced docstring N=25,000.

## References
- [Flajolet et al. (2007) HyperLogLog: the analysis of a near-optimal cardinality estimation algorithm](https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf)
- [Cormode & Muthukrishnan (2005) An Improved Data Stream Summary: The Count-Min Sketch and its Applications](https://dimacs.rutgers.edu/~graham/pubs/papers/cm-full.pdf)
- [Estan & Varghese (2002) New Directions in Traffic Measurement and Accounting (Conservative Update)](https://dl.acm.org/doi/10.1145/633025.633056)
