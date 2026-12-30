# LSM-Tree Storage Engine with WAL, Bloom Filters & Multi-Level Atomic Compaction

- **Batch / Slot**: `20261231-g30t` / `P15`
- **Category**: `G` (Interactive / AI / Systems)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/lsm_engine.py`

## Overview

Persistent Python LSM-Tree key-value storage engine featuring CRC32-checksummed Write-Ahead Log (WAL) crash recovery, sorted immutable SSTables with Bloom filters and sparse indexes, out-of-band binary tombstones, and atomic L0->L1->L2 leveled compaction.

## Core Mechanism

Out-of-band tombstone flag (`deleted: bool`) preventing string collision, atomic write-fsync-swap-then-delete compaction with manifest durability, Bloom-filter fast-negative lookups, and recursive L0->L1->L2 compaction.

## Reference Projects & Gap Analysis

- https://github.com/khageshsaini/python-lsm-db
- https://github.com/UmutKorkmaz/Python-LSM-SSTable-KeyValueStore
- https://github.com/chrislessard/LSM-Tree

**Gap Analysis**: Toy Python LSM implementations use in-band tombstone strings (corrupting user values), delete old SSTables before writing compacted outputs, or stop at L0->L1. This engine fixes all three durability/correctness bugs.

## Key Verified Results

- Verified WAL crash recovery, Bloom filter acceleration, literal tombstone-string round-trip, and multi-level L0->L1->L2 atomic compaction.
- **All unit & durability tests passing**.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P15` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent systems & interactive QA reviewer (R5)) followed by targeted fixes: Replaced in-band `TOMBSTONE` sentinel string with out-of-band boolean deletion record (so storing literal `'__TOMBSTONE__'` works safely), switched compaction to atomic write-then-swap-then-unlink, and implemented L1->L2 leveled compaction.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
