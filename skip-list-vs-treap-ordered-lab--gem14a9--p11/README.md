# Exploratory Lab: Randomized Ordered Set Balancing (Skip List vs Treap vs Sorted Array vs Unbalanced BST)

- **Project ID**: `skip-list-vs-treap-ordered-lab--gem14a9--p11`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P11` | **Category**: `E (探索研发与对照实验)`
- **Entrypoint**: `ordered_set_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`
- **Official Verdict (3 Independent Reviewers)**: `部分成立`

## Overview

12-seed ordered-set benchmark (N=4,000, Q=4,000) comparing SkipList (p=0.5 & p=0.25), Treap, Sorted Array (10.98 cmps), and Unbalanced BST. Treap cuts uniform lookup comparisons by 37.17% vs SkipList(0.5) and both survive sorted-append (ratio 0.999–1.005 vs BST 137.1×), but SkipList(0.25) pointer reduction is 33.63% (<35% H1 threshold, constrained by the 33.33% geometric ceiling). Official verdict: 部分成立.

## Benchmark Visualization

![Benchmark Plot](benchmark_plot.png)

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `ordered_set_lab.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Implemented the missing Sorted_Array (bisect) baseline (10.98 mean cmps), removed dead bst_rand code, logged theoretical 33.33% geometric pointer-reduction ceiling and per-node field overhead without moving preregistered H1/H2 thresholds; 3/3 unanimous verdict: 部分成立.

## Authoritative References

- [Pugh, W. (1990) Skip Lists: A Probabilistic Alternative to Balanced Trees — CACM](https://doi.org/10.1145/78973.78977)
- [Seidel, R. & Aragon, C. R. (1996) Randomized Search Trees (Treaps) — Algorithmica](https://doi.org/10.1007/BF01940876)
- [Knuth, D. E. (1998) The Art of Computer Programming, Vol. 3: Sorting and Searching](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
