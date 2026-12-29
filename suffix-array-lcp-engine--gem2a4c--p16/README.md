# From-Scratch O(n log n) Prefix-Doubling Suffix Array + Kasai O(n) LCP Engine

- **Project ID**: `suffix-array-lcp-engine--gem2a4c--p16`
- **Batch**: `20261230-gem-2a4c` (`P16`, Category `G`)
- **Entrypoint**: `suffix_array.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Pure-Python O(n log n) two-pass counting-sort prefix-doubling Suffix Array + Kasai O(n) LCP engine supporting O(m log n) substring search, longest repeated substring, and exact distinct substring counting (200-trial fuzz + 50KB DNA bench).

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer C flagged that V1 used comparison-based sa.sort(key=...) (O(n log^2 n) instead of claimed O(n log n)) plus unused imports.
- **V3**: Replaced comparison sort with true O(n log n) two-pass counting/radix sort in prefix doubling, removed unused imports, and passed 200-trial fuzz + Unicode + 50KB DNA benchmark (115.78 ms build, 0.06 ms queries).

## Authoritative References
- [Manber & Myers (1993) Suffix Arrays: A New Method for On-Line String Searches, SIAM J. Comput.](https://epubs.siam.org/doi/10.1137/0222058)
- [Kasai et al. (2001) Linear-Time Longest-Common-Prefix Computation in Suffix Arrays and Its Applications, CPM](https://link.springer.com/chapter/10.1007/3-540-48194-X_17)
- [CP-Algorithms — Suffix Array Construction in O(n log n)](https://cp-algorithms.com/string/suffix-array.html)
