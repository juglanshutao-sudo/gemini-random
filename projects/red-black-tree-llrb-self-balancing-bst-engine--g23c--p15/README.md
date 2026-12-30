# Left-Leaning Red-Black Tree (Sedgewick 2008) Engine

- **Batch / Slot**: `20261231-g23c` / `P15`
- **Domain**: `G` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Complete Sedgewick (2008) Left-Leaning Red-Black Tree with insert, delete, delete_min, in-order items, height, and size-checked red-black invariant verifier.

## V2 Adversarial Review & Remediation Highlights
Implemented _move_red_left, _move_red_right, delete_min, and delete(key); extended verify_invariants() to verify traversed node count equals _size; added 120-key randomized insert + delete-all invariant stress tests and sorted-insert balance test.
## Verified Reference Projects & Literature
- https://sedgewick.io/wp-content/themes/sedgewick/papers/2008LLRB.pdf
- https://sedgewick.io/wp-content/themes/sedgewick/papers/1978Dichromatic.pdf
- https://en.wikipedia.org/wiki/Red%E2%80%93black_tree
- https://en.wikipedia.org/wiki/Left-leaning_red%E2%80%93black_tree

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
