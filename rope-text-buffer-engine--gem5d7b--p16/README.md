# From-Scratch AVL-Balanced Rope Text Buffer Engine (`rope-text-buffer-engine--gem5d7b--p16`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P16` | **Category**: `G`
- **Entrypoint**: `rope_engine.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Pure-Python immutable-node AVL-balanced Rope text buffer supporting O(log n) insert/delete/slice/concat/split, O(log n) line-to-offset indexing, and randomized fuzz verification.

## Independent Review & V3 Iteration
Reviewer C ran 2000-op stress fuzz with CJK/emoji/empty/edge newlines (ALL PASS) and noted verify_avl_invariant omitted internal-node newlines check; fixed in V3.

## References
- [Boehm, Atkinson & Plass (1995) Ropes: an Alternative to Strings, Software: Practice & Experience](https://www.cs.rit.edu/usr/local/pub/jeh/courses/QUARTERS/FP/Labs/CedarRope/rope-paper.pdf)
- [Ropey: A UTF-8 Text Rope for Rust](https://github.com/cessen/ropey)
- [Xi Editor: Rope Science](https://xi-editor.io/docs/rope_science_00.html)
