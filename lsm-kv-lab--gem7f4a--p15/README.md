# LSM-KV Lab (`P15`)

- **项目编号**：`lsm-kv-lab--gem7f4a--p15`
- **类别**：G · 基础系统
- **当前状态**：`已完成`（阶段 `V3`，独立评审数 `3`）

## 项目简介

From-scratch durable LSM-Tree storage engine (CRC32 WAL, MemTable, SSTables, Bloom filters, range scan) experimentally comparing Leveled vs Tiered Compaction across 3 seeds on Uniform and Zipfian workloads.

## 探索假设与研究结论

- **可反驳假设**：Leveled Compaction incurs >1.25x higher Write Amplification than Tiered Compaction while achieving lower Space Amplification and lower p99 point-read latency, except under Zipfian skew where MemTable coalescing narrows both WA and SA gaps.
- **研究结论标签**：`仅部分获得支持`

## 优秀参照与差距对比

- **RocksDB** (https://github.com/facebook/rocksdb): Adopted RocksDB minimal-overlap Leveled victim selection in V3; single-threaded Python vs C++
- **LevelDB** (https://github.com/google/leveldb): Compact educational binary format with manifest-before-WAL-truncate durability
- **RUM Conjecture / Monkey** (https://github.com/codecrafters-io/build-your-own-x): Empirically quantified WA/SA/Bloom-skip trade-offs across Uniform vs Zipfian workloads

## V0—V3 实质迭代记录

- **V0**: Build working WAL + MemTable + SSTable + Bloom filter engine with Leveled & Tiered compaction — Implemented lsm_kv.py and durability/scan unit tests *(验证：2 unit tests passed (0.019s))*
- **V1**: Run Uniform vs Zipfian compaction benchmark and plot WA/SA/p99 — Implemented benchmark.py; generated compaction_comparison.png *(验证：Uniform Leveled WA=5.18 vs Tiered 3.45; SA=1.24 vs 2.68)*
- **V2**: Fix critical bugs caught by Independent Reviewers #1, #2, and #3 — Fixed Tiered tombstone resurrection (l>=lvl+1), WAL tail truncation on recovery, manifest-before-WAL-truncate durability ordering, CRC32 over klen/vlen, and in-range odd-key Bloom negative lookups *(验证：1500-op put/delete fuzz test passed with 0 resurrections on BOTH strategies; multi-restart WAL corruption test passed)*
- **V3**: Reduce Leveled WA via minimal-overlap victim selection and run 3-seed mixed-delete benchmark — Added minimal-overlap victim picker, sparse-index range_scan, 8% deletes, and 3-seed (42,99,137) benchmark *(验证：Uniform Leveled WA dropped 5.18->4.783±0.015 vs Tiered 3.613±0.005; SA 1.524 vs 2.617; Bloom filters skipped 1808-2458 probes (~1.1% FP). Honest conclusion: 仅部分获得支持)*

## 独立评审闭环摘要

3 independent reviewers caught critical Tiered tombstone resurrection, WAL tail truncation bug, manifest ordering, and Bloom benchmark bypass; all fixed and verified via 1500-op fuzzing and 3-seed benchmarks.
