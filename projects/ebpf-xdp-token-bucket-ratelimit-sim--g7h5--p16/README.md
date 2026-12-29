# Token Bucket, GCRA & Deficit Round Robin (DRR) Rate-Limiter Simulator

- **Batch**: `20261230-g7h5` | **Slot**: `P16` | **Category**: `G`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/ratelimit_sim.py`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `not_applicable_cli`

## Summary
Packet-level rate-limiting and fair-queuing simulator verifying exact per-packet Token Bucket vs GCRA equivalence alongside Deficit Round Robin (DRR) multi-flow fairness.

## Core Mechanism
Monotonic timestamp guard against out-of-order packets, variable-cost GCRA with 1e-9 boundary tolerance, strict rate/burst/quantum/packet-size validation, and Jain's fairness telemetry.

## Verified V2/V3 Benchmark & Test Results
65-packet bursty trace: TokenBucket & GCRA match 30/30 with per_packet_exact_match=true; DRR across 64B/512B/1500B flows achieves Jain's fairness=0.9994.

## Verified References
- https://web.stanford.edu/class/ee384x/EE384X/papers/DRR.pdf
- https://www.itu.int/epublications/publication/itu-t-y-1221-2010-06-traffic-control-and-congestion-control-in-ip-based-networks
- https://github.com/boinkor-net/governor
- https://github.com/brandur/redis-cell
- https://github.com/go-redis/redis_rate
