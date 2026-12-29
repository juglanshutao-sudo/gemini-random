# ARIES Write-Ahead Logging (WAL) & Crash Recovery Simulator

- **Batch**: `20261230-g6f4` | **Slot**: `P15` | **Category**: `G`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/aries_wal.py`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `not_applicable_cli`

## Summary
Transactional storage engine simulator implementing ARIES three-phase recovery (Analysis, Redo repeating history, Undo with Compensation Log Records), fuzzy checkpoints, and repeated mid-undo crashes.

## Core Mechanism
LSN-ordered WAL with pageLSN/recLSN dirty-page table, Compensation Log Records (CLRs) with undoNextLSN, active abort(), fuzzy checkpoint(), and crash_after_undos fault-injection harness.

## Verified V2/V3 Benchmark & Test Results
Mid-undo crash (losers=[2], redo=1, undo=1, crashed_mid_undo=True, pages={A:100,B:999}) -> second recovery replays CLR idempotently (redo=2, undo=1, crashed_mid_undo=False, final_pages={A:150,B:200}).

## Verified References
- https://web.stanford.edu/class/cs345d-01/rl/aries.pdf
- https://15445.courses.cs.cmu.edu/spring2024/slides/20-logging.pdf
- https://github.com/yixuaz/DBMS_ARIES
