# Exploratory Lab: Near-Duplicate Document Detection (MinHash 128 vs SimHash 64-bit vs Exact Jaccard)

- **Project ID**: `simhash-vs-minhash-dedup-lab--gem13f2--p15`
- **Batch**: `20261230-gem-13f2` (`P15`)
- **Category**: `E` — 探索研发与对照实验
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `3`

## Overview

12-seed near-duplicate detection benchmark comparing 128-perm MinHash, 64-bit SimHash, and Exact Jaccard under 20% token mutation and 35% shared boilerplate stress. Fixing V1's uint64 overflow confirms exact MinHash unbiasedness, yet H1 fails under preregistered threshold 0.40 (MinHash F1=0.208, mean positive 3-shingle Jaccard=0.3403; oracle F1=1.000) and H2's +0.08 AUC margin fails (+0.0421). Official verdict: 已否证.

## Official Exploratory Verdict

- **Official Verdict**: `已否证` (unanimous across 3 independent reviewers)
- **Artifacts**: `results.json`, `benchmark_plot.png` (12 seeds, V3 verified)

![Benchmark Plot](benchmark_plot.png)

## How to Run

```bash
python3 dedup_sketch_lab.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `dedup_sketch_lab.py` and passed initial syntax/unit tests.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Fixed CRITICAL uint64 overflow in minhash_sig via 2-universal Mersenne modulus P=2^31-1 (verified unbiased in self-test), added diagnostic oracle-threshold F1 and positive Jaccard stats without moving preregistered goalposts, and moved left-panel legend to upper left.

## References

- [Broder, A. Z. (1997) On the Resemblance and Containment of Documents (MinHash) — SEQUENCES](https://doi.org/10.1109/SEQUEN.1997.666900)
- [Charikar, M. S. (2002) Similarity Estimation Techniques from Rounding Algorithms (SimHash) — STOC](https://doi.org/10.1145/509907.509965)
- [Manku, G. S., Jain, A. & Das Sarma, A. (2007) Detecting Near-Duplicates for Web Crawling — WWW](https://doi.org/10.1145/1242572.1242592)
