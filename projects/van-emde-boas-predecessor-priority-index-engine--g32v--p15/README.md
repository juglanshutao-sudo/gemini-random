# van Emde Boas (vEB) O(log log U) Predecessor & Priority Index Engine

- **Batch / Slot**: `20261231-g32v` / `P15`
- **Category**: `G` (Interactive / Systems / AI)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Pure-Python van Emde Boas tree supporting O(log log U) insert, delete, membership, successor, predecessor, pop_min, and pop_max over integer universes U = 2^k, verified against sorted-set ground truth.

## Core Mechanism
Recursive upper/lower square-root universe decomposition with lazy min storage (min not duplicated in clusters), exact summary cluster cleanup on delete, Python bool-subclass rejection, and O(1) size tracking.

## Reference Projects & Gap Analysis
- https://github.com/jhomswk/Van_Emde_Boas_Tree
- https://github.com/phunkasem/VEBTree
- https://github.com/diogomg/van-emde-boas-tree
- https://github.com/Hegdahl/flat-veb

**Gap Analysis**: Educational vEB implementations frequently mishandle summary deletion when a cluster empties or silently accept Python booleans as integers. This engine enforces strict integer bounds, verified summary cleanup, and full priority-queue ops.

## V2 Remediation Highlights
Rejected Python bool subclass inputs, added __len__/pop_min/pop_max, fixed recursive summary cleanup on empty clusters, and expanded randomized fuzz-against-set tests.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
