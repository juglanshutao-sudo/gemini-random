# LSM-Tree Compaction Policy & Monkey Optimal Bloom-Filter Simulator

- **Batch / Slot**: `20261230-g2b7` / `P03`
- **Category**: `G` | **Exploration**: `True` | **Real-Demand**: `False`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: meta/rocksdb, cockroachdb/pebble, Monkey (SIGMOD '17) & Dostoevsky (SIGMOD '18)

## V2–V3 Review Fixes
Fixed Monkey iterative water-filling bit-budget conservation, final memtable flush for non-zero on-disk lookup RAF, dynamic deepest-level Lazy Leveling, and Panel B legend headroom.
