# From-Scratch Order-m B+ Tree Index Engine (`P16`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `G`
- **Entrypoint**: `bplustree.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
From-scratch order-m B+ Tree storage index supporting insertion with node splitting, point lookup, leaf-linked range scans [lo, hi], deletion with sibling borrow/merge, and full structural invariant verification.

## V2 → V3 Independent Review & Hardening
Reviewer C ran an exhaustive stress matrix across orders 3, 4, 7 (200 random inserts/overwrites/full drain, left/right-edge sequential deletes, Unicode/prefix string keys, leaf-link cycle & range checks after every step) — ALL PASS with zero invariant violations.

## References
- [Comer (1979) The Ubiquitous B-Tree (ACM Computing Surveys)](https://dl.acm.org/doi/10.1145/356770.356776)
- [CMU 15-445 Database Systems — B+ Tree Index Design & Rebalancing](https://15445.courses.cs.cmu.edu/)
- [SQLite File Format — B-Tree Pages & Interior/Leaf Cells](https://www.sqlite.org/fileformat2.html#b_tree_pages)
