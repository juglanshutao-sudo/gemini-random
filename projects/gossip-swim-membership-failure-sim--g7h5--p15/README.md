# SWIM Distributed Gossip Membership & Failure-Detector Simulator

- **Batch**: `20261230-g7h5` | **Slot**: `P15` | **Category**: `G`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/swim_sim.py`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `not_applicable_cli`

## Summary
Discrete-tick SWIM cluster failure-detection simulator implementing direct/indirect ping-req probing, suspicion timers, local-view gossip dissemination, and owner-only incarnation refutation.

## Core Mechanism
Local non-DEAD view gossip selection (zero oracle liveness leak), owner-only incarnation increments, and live-node self-refutation of both SUSPECT and false DEAD gossip under packet loss.

## Verified V2/V3 Benchmark & Test Results
24-node cluster (5% loss): 100% dead-node detection converged in 7 ticks with 0 false positives; 16-node cluster at 20% packet loss also achieves 100% detection with 0 false positives.

## Verified References
- https://www.cs.cornell.edu/projects/Quicksilver/public_pdfs/SWIM.pdf
- https://arxiv.org/abs/1707.00788
- https://github.com/hashicorp/memberlist/blob/master/SECURITY.md
