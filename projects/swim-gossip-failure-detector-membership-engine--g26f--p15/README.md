# SWIM Gossip Failure Detector & Membership Protocol Engine

**Batch**: `20261231-g26f` | **Slot**: `P15` | **Domain**: `G` | **Category**: `systems` | **Status**: `V3`

## Overview
Discrete-event SWIM (Das, Gupta & Motivala 2002) membership engine implementing direct PING/ACK, k-peer indirect PING-REQ, incarnation-based self-refutation, and infection-style piggybacked gossip.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R5 (Systems & Interactive QA)

- Hardened self-refutation to also refute erroneous DEAD gossip targeting an alive local node, treated DEAD as terminal for remote peers, enforced bidirectional PING/ACK reachability, and cleared SUSPECT upon direct probe ACK.
- Added explicit self-refutation unit test verifying incarnation increment and ALIVE gossip enqueueing.

## Verified References
- [Das, Gupta & Motivala (DSN 2002) — SWIM: Scalable Weakly-consistent Infection-style Process Group Membership Protocol (PDF)](https://www.cs.cornell.edu/projects/Quicksilver/public_pdfs/SWIM.pdf)
- [Dadgar, Phillips & Currey (2017) — Lifeguard: Local Health Awareness for More Accurate Failure Detection (arXiv)](https://arxiv.org/abs/1707.00788)
- [HashiCorp memberlist (GitHub)](https://github.com/hashicorp/memberlist)
- [Wikipedia — SWIM Protocol](https://en.wikipedia.org/wiki/SWIM_Protocol)
