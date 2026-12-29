# Raft Consensus Simulator (`P15` · Batch `20261230-gem-9b2e`)

- **Category**: `G` | **Status**: `已完成 (V3)` | **Independent Reviews**: `3`
- **Entrypoint**: `raft_sim.py`
- **Exploratory R&D Official Verdict**: `支持`

## Overview
Exploratory R&D deterministic 5-node Raft discrete-event simulator with Election Safety, full-prefix Log Matching & State Machine Safety checkers, and Ongaro §9.6 Pre-Vote ablation across partition-heal and packet-drop regimes.

## V2 Independent Review & Fixes
3-Reviewer Verdict: 支持 (Unanimous A & C). V2 MAJOR FIX from Reviewer B: fixed Figure-2 match_idx=prev_idx+len(entries), follower commit_index bound, full-prefix Log Matching & State Machine Safety checks; 0 safety violations across all default + 40 adversarial stress runs; 87.8% term-inflation reduction.

## References
- [Ongaro & Ousterhout (2014) In Search of an Understandable Consensus Algorithm (Raft)](https://raft.github.io/raft.pdf)
- [Diego Ongaro (2014) PhD Thesis §9.6: Preventing Disruptions When a Server Rejoins (Pre-Vote)](https://web.stanford.edu/~ouster/cgi-bin/papers/OngaroPhD.pdf)
- [The Secret Lives of Data: Raft Visualization](https://thesecretlivesofdata.com/raft/)
