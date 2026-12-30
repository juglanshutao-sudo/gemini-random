# Fenwick Tree (BIT) & Lazy-Propagation Segment Tree Range-Query Engine

- **Project ID**: `fenwick-segment-tree-engine--gem11d4--p16`
- **Batch**: `20261230-gem-11d4` (`P16`, Category `G`)
- **Entrypoint**: `range_query_engine.py`
- **Independent Reviews**: 1

## Overview
Zero-dependency Python library implementing O(log n) Fenwick Tree (point update, prefix/range sum, binary-lifting lower_bound) and Lazy-Propagation Segment Tree (range add, range sum, range min), verified against a brute-force oracle across 200 randomized fuzz operations.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable range_query_engine.py prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: MAJOR V2 fix: replaced hardcoded 10**18 sentinel in LazySegmentTree._query_min with math.inf so arbitrary >10^18 integer values never silently corrupt range-minimum queries.

## Authoritative References
- [Fenwick (1994) A New Data Structure for Cumulative Frequency Tables, Software: Practice and Experience](https://doi.org/10.1002/spe.4380240306)
- [CP-Algorithms — Segment Tree & Lazy Propagation](https://cp-algorithms.com/data_structures/segment_tree.html)
- [CP-Algorithms — Fenwick Tree (Binary Indexed Tree)](https://cp-algorithms.com/data_structures/fenwick.html)
