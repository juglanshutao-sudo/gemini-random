# CRDT Collaborative Text Lab (`P16` · Batch `20261230-gem-9b2e`)

- **Category**: `G` | **Status**: `已完成 (V3)` | **Independent Reviews**: `1`
- **Entrypoint**: `rga_crdt.py`

## Overview
From-scratch operation-based Replicated Growable Array (RGA) CRDT with Lamport clocks, pending-delete tombstones, and causal-dependency buffering achieving Strong Eventual Consistency under globally shuffled non-causal delivery.

## V2 Independent Review & Fixes
V2 CRITICAL FIX from Reviewers B & C: fixed empty-doc local_insert IndexError, added pending_deletes tombstone set and pending_inserts causal buffer; verified 100% convergence on del-before-ins and 7-seed globally shuffled 5-replica non-causal delivery.

## References
- [Roh et al. (2011) Replicated Abstract Data Types: Building Blocks for Collaborative Applications (RGA)](https://doi.org/10.1016/j.jpdc.2010.12.006)
- [Shapiro et al. (2011) Conflict-Free Replicated Data Types (CRDTs)](https://hal.inria.fr/inria-00609399)
- [Martin Kleppmann: CRDT Research & Automerge](https://crdt.tech/)
