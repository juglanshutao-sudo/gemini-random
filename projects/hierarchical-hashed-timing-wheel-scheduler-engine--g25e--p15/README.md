# Hierarchical Hashed Timing Wheel O(1) Timer Scheduler Engine

> Batch `20261231-g25e` · Slot `P15` · Domain `G` · Category `systems` · Stage `V3`

## Overview
Pure-Python multi-level cascading Hierarchical Hashed Timing Wheel (Varghese & Lauck) delivering O(1) schedule, O(1) cancel (including safe self-cancellation inside periodic callbacks), re-entrant zero-delay firing, and amortized O(1) tick advancement.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
```

## V2 Adversarial Review Highlights

- Closed R5 P0 by keeping active entries in _entries during callback invocation so periodic timers can safely self-cancel inside their own callback without resurrecting.
- Closed R5 P1 by draining level-0 buckets in a while loop so re-entrant schedule(delay=0) fires on the current tick instead of waiting a full wheel revolution.
- Added unit tests for periodic self-cancellation and re-entrant zero-delay scheduling.

## Authoritative References

- [Varghese & Lauck (ACM SOSP 1987), Hashed and Hierarchical Timing Wheels](https://www.cs.columbia.edu/~nahum/w6998/papers/sosp87-timing-wheels.pdf)
- [Netty API Reference — HashedWheelTimer](https://netty.io/4.1/api/io/netty/util/HashedWheelTimer.html)
- [LWN.net (2015), Reinventing the timer wheel](https://lwn.net/Articles/646950/)
