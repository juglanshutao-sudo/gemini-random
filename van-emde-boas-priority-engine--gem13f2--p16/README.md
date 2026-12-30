# van Emde Boas Tree O(log log U) Priority Queue & Predecessor Engine

- **Project ID**: `van-emde-boas-priority-engine--gem13f2--p16`
- **Batch**: `20261230-gem-13f2` (`P16`)
- **Category**: `G` — 算法与数据结构引擎
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Zero-dependency Python implementation of a sparse-cluster van Emde Boas tree supporting O(log log U) insert, delete, member, min, max, successor, and predecessor queries over integer universes U = 2^k, fuzz-tested across 1,950 randomized operations against a sorted reference.

## How to Run

```bash
python3 veb_engine.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `veb_engine.py` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Rejected bool keys in _check_bounds and __init__ (isinstance(x, bool)), and expanded self-test to cover U in (2, 8, 32, 65536), member(), boundary keys 0 and U-1, and 1,950 randomized fuzz ops.

## References

- [van Emde Boas, P. (1975) Preserving Order in a Forest in Less Than Logarithmic Time — FOCS](https://doi.org/10.1109/SFCS.1975.26)
- [Cormen, T. H. et al. (2022) Introduction to Algorithms (CLRS, 4th Ed.) — Chapter 20: van Emde Boas Trees](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Demaine, E. D. — MIT 6.851 Advanced Data Structures: Integer Data Structures (vEB Trees)](https://courses.csail.mit.edu/6.851/)
