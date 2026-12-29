# P16 · Deterministic Raft Consensus & Network Partition Simulator

- **Batch**: `20261230-g3c9` | **Category**: `G` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Interactive / Systems / AI
- **Independent Review**: 1 independent reviewer (Interactive/Systems Audit)
- **Visual Verification**: `not_applicable_cli`

## Overview
Discrete-event deterministic Raft consensus simulator modeling leader election, PreVote, log replication, network partitions, stale-leader isolation, and safety invariants.

## Core Mechanism
Strict Raft §5.3 log conflict truncation (including on empty heartbeats), exact `match_index` tracking, monotonic `commit_index`, and leader-lease-aware PreVote.

## Key Results & Verification
Verifies Election Safety, Log Matching, and State Machine Safety across split-brain partition, heal, and stale-leader rejoin scenarios.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/raft_sim.py`

## Verified References
- https://raft.github.io/raft.pdf
- https://github.com/hashicorp/raft
- https://github.com/etcd-io/raft

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
