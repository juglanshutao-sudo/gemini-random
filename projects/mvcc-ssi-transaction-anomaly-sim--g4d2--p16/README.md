# MVCC & Serializable Snapshot Isolation (SSI) Anomaly Simulator

- **Batch / Slot**: `20261230-g4d2` / `P16`
- **Category**: `G` (Interactive / AI / Systems)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/mvcc_ssi.py`
- **Independent Review**: 1 independent reviewer (Interactive/AI/Systems Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Database concurrency-control simulator modeling Read Committed (RC), Snapshot Isolation (SI), and Serializable Snapshot Isolation (SSI) with rw-antidependency dangerous-structure detection.

## Core Mechanism

Multi-version tuple store, SIREAD lock tracking, directed `rw_edges` graph cycle/pivot detection preventing write-skew (G2-item) under SSI, and clean abort-state pruning.

## V2 Adversarial Review Fixes

- Validated `isolation in {'RC', 'SI', 'SSI'}` on transaction creation.
- Implemented `_abort(tx)` to clean up `siread_locks` and prune directed `rw_edges` so aborted transactions never cause phantom SSI aborts.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://ses.library.usyd.edu.au/bitstream/handle/2123/5353/michael-cahill-2009-thesis.pdf
- https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr-95-51.pdf
- https://github.com/ept/hermitage
