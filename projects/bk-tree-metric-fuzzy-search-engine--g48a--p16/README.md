# BK-Tree Metric-Space Fuzzy Search Engine (True Damerau-Levenshtein & Levenshtein)

- **Batch / Slot**: `20270101-g48a` / `P16`
- **Category**: `G` | **Exploration**: `False` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Zero-dependency pure-Python Burkhard-Keller (BK) Tree for sub-linear fuzzy string search using triangle-inequality pruning, powered by true unconstrained Damerau-Levenshtein (Lowrance-Wagner) and Levenshtein metrics with strict integer-metric validation.

## Key Verified V2 Highlights

- Verified 100% recall equivalence against brute-force scan across Levenshtein and True Damerau-Levenshtein metrics.
- R5 V2 hardening: replaced OSA (which violated triangle inequality on ['ca','ac'] vs 'abc') with Lowrance-Wagner True Damerau-Levenshtein, enforced non-negative int metric returns, and avoided TypeError when sorting heterogeneous items.

## Reference Projects & Gap Analysis

- **[pybktree](https://github.com/Jetsetter/pybktree)**: Minimal BK-tree wrapper that does not ship a built-in true unconstrained Damerau-Levenshtein metric or runtime non-int metric validation.
- **[SymSpell](https://github.com/wolfgarbe/SymSpell)**: Delete-hash spelling corrector trading memory for fixed edit distance rather than general metric-space BK-tree traversal.
- **[RapidFuzz](https://github.com/rapidfuzz/RapidFuzz)**: C++ pairwise similarity library without a built-in metric BK-tree index structure.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R5 (Studios & Systems Engines QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
