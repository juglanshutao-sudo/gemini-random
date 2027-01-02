# CRDT Sync Lab: LWW-Element-Set & RGA Sequence Convergence

- **Batch / Slot**: `20261230-g5e3` / `P15`
- **Category**: `G` (Interactive / AI / Systems)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/crdt_lab.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Deterministic multi-replica CRDT laboratory implementing both Replicated Growable Array (RGA) collaborative text sequences and Last-Write-Wins Element-Sets (LWWSet) with out-of-order, duplicated, and partitioned message delivery tests.

## Core Mechanism

Lamport-clock RGA with unknown-parent atomic guard prior to state mutation, plus full LWWSet supporting add/remove bias and idempotent commutative-associative merge convergence.

## Verified Results & Findings

Verified strong eventual convergence across 3 replicas under shuffled and duplicated network delivery (rga_converged=true, lww_converged=true).

## V2 Adversarial Review Remediation

- Implemented the complete LWWSet class (add/remove bias, lookup, and commutative merge) to fulfill the project scope.
- Guarded unknown parent IDs in RGASequence.insert_after before mutating local replica state.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://dsf.berkeley.edu/cs286/papers/crdt-tr2011.pdf
- https://github.com/automerge/automerge
- https://github.com/yjs/yjs
- https://arxiv.org/html/1903.06560v1
