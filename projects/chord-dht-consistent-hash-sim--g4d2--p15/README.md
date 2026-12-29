# Chord DHT Finger-Table & Bounded-Load Consistent Hashing Simulator

- **Batch / Slot**: `20261230-g4d2` / `P15`
- **Category**: `G` (Interactive / AI / Systems)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/chord_sim.py`
- **Independent Review**: 1 independent reviewer (Interactive/AI/Systems Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Distributed systems simulator implementing Chord finger-table routing (`O(log N)` hops) alongside Mirrokni et al. consistent hashing with bounded loads (`(1+ε)` capacity cap).

## Core Mechanism

Deterministic SHA-1/ring placement, finger-table hop telemetry (64 nodes: 3.874 avg hops, max 7 vs theoretical `0.5 log2 N = 3.0`), and bounded-load virtual-node balancer (0 overflows, Gini 0.1198).

## Verified V2 Benchmark Results

| Metric | Value |
| :--- | ---: |
| Chord Ring Size | 64 nodes |
| Avg Lookup Hops / Max Hops | 3.874 / 7 (theory `0.5 log2 N = 3.0`) |
| Bounded-Load Capacity Cap | 125 (min 68, max 125, **0 overflows**) |
| Load Distribution Gini | 0.1198 |

## V2 Adversarial Review Fixes

- Guarded empty rings, unknown `start_node`, `epsilon < 0`, and `vnodes < 1` with explicit `ValueError`.
- Short-circuited single-node ring lookups to `0` hops instead of spinning through finger tables.

## How to Run & Verify

```bash
python3 src/chord_sim.py && python3 -m unittest discover -s tests -v
```

## Verified References

- https://www.cs.princeton.edu/courses/archive/spring14/cos461/papers/chord-ton.pdf
- https://arxiv.org/abs/1608.01350
- https://github.com/buraksezer/consistent
