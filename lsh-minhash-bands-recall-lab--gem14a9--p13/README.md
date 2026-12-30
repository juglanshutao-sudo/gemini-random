# Exploratory Lab: MinHash-LSH Banding S-Curve Calibration ((b=32,r=4) vs (b=16,r=8) vs (b=8,r=16))

- **Project ID**: `lsh-minhash-bands-recall-lab--gem14a9--p13`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P13` | **Category**: `E (探索研发与对照实验)`
- **Entrypoint**: `lsh_bands_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`
- **Official Verdict (3 Independent Reviewers)**: `有条件成立`

## Overview

12-seed LSH banding S-curve calibration plus real 128-perm universal-hash shingle diagnostic arm. In the preregistered benchmark, (b=16,r=8) recovers 99.58% at J=0.85 with 99.9% candidate reduction, and (b=32,r=4) hits 84.17% vs 0.0% for (b=8,r=16) at J=0.50 (3.15 pp from theory). Real shingle diagnostic with J≈0.25 distractors confirms 5.5/40 FPs for (32,4) vs 0.0 FPs for (16,8). Official verdict: 有条件成立.

## Benchmark Visualization

![Benchmark Plot](benchmark_plot.png)

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `lsh_bands_lab.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Preserved preregistered S-curve benchmark with per-seed std, added genuine 128-permutation universal-hash (mod 2^31-1) shingle diagnostic arm with 40 near-boundary J≈0.25 distractors, and relocated right-panel legend to upper-center so 0.0% is unobstructed; 3/3 unanimous verdict: 有条件成立.

## Authoritative References

- [Broder, A. Z. (1997) On the resemblance and containment of documents — SEQUENCES](https://doi.org/10.1109/SEQUEN.1997.666900)
- [Indyk, P. & Motwani, R. (1998) Approximate Nearest Neighbors: Towards Removing the Curse of Dimensionality — STOC](https://doi.org/10.1145/276698.276876)
- [Leskovec, J., Rajaraman, A. & Ullman, J. D. (2020) Mining of Massive Datasets, 3rd Ed. — Ch. 3 Finding Similar Items](http://www.mmds.org/)
