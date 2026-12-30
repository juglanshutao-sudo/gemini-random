# Curse of Dimensionality in Exact 1-NN: KD-Tree vs Ball-Tree vs Brute-Force Lab

- **Project ID**: `kdtree-vs-balltree-ann-lab--gem11d4--p11`
- **Batch**: `20261230-gem-11d4` (`P11`, Category `E`)
- **Entrypoint**: `spatial_index_lab.py`
- **Independent Reviews**: 3

## Overview
12-seed exploratory R&D lab testing exact 1-NN pruning breakdown across D=2..32 (N=2000 uniform): D=2/4 max visited 5.64%, D=16 KD visited 99.85%, D=32 both 100.0% (Ball-Tree total leaf+center 112.75%) with KD 9.77x and Ball-Tree 17.7x slower than vectorized Brute-Force.

## Exploratory R&D Verdict
- **Official Verdict**: `有条件成立`
- **Artifacts**: `results.json` (12-seed metrics), `benchmark_plot.png` (visually inspected)

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable spatial_index_lab.py prototype, passed initial syntax/unit tests and 12-seed benchmark + PNG visual check.
- **V2**: Completed 3 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: Eliminated redundant np.linalg.norm double-computation in query_balltree (D=32 wall-clock ratio 22.21x -> 17.7x), tracked Ball-Tree internal center evals (total 112.75% at D=32), and documented Python-recursion vs NumPy-BLAS wall-clock caveat under official verdict 有条件成立.

## Authoritative References
- [Bentley (1975) Multidimensional Binary Search Trees Used for Associative Searching, CACM](https://doi.org/10.1145/361002.361007)
- [Omohundro (1989) Five Balltree Construction Algorithms, ICSI TR-89-063](https://www.icsi.berkeley.edu/icsi/node/2101)
- [Beyer et al. (1999) When Is 'Nearest Neighbor' Meaningful?, ICDT](https://doi.org/10.1007/3-540-49257-7_15)
