# Cartesian Tree + Euler Tour Sparse Table O(1) RMQ Engine

- **Batch / Slot**: `20270101-g47a` / `P16`
- **Category**: `G` | **Exploration R&D**: `False` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R5 (c_8683272480e71a09 Studios & Engines QA)

## Overview
Zero-dependency Python range-minimum-query (RMQ) engine implementing O(n) monotonic-stack Cartesian Tree construction, O(n) Euler Tour + depth reduction to ±1 RMQ, and O(n log n) / O(1) Sparse Table LCA queries with runtime-checked structural invariants.

## Verified V2/V3 Highlights
- Exhaustively verified against brute-force `min` across all `(l, r)` subranges on random and adversarial arrays (`2/2` unit tests PASS under both `python3` and `python3 -O`).
- R5 V2 hardening: rejects `NaN` inputs at construction and validates both Cartesian heap/inorder invariants AND Euler-tour adjacency/first-occurrence invariants using explicit `if`/`ValueError` checks (safe under `-O`).

## Reference Projects & Gap Analysis
- **[Bender & Farach-Colton (2000) The LCA Problem Revisited](https://doi.org/10.1007/10719839_9)** — Gap: Foundational theoretical paper; this engine provides a clean, invariant-verified Python implementation of the Cartesian-Tree -> Euler-Tour -> Sparse-Table pipeline.
- **[CP-Algorithms Sparse Table & Cartesian Tree](https://cp-algorithms.com/data_structures/sparse-table.html)** — Gap: Separate C++ competitive-programming snippets without integrated structural invariant verification or `python3 -O` safety.
- **[SciPy / NumPy argmin slicing](https://numpy.org/)** — Gap: O(n) per-query scan rather than O(1) preprocessed RMQ.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
