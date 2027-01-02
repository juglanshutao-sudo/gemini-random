# Memory Allocator Benchmark: Bump vs Best-Fit FreeList vs Binary Buddy vs O(1) Slab

- **批次 / 槽位**: `20261230-g8m3` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats)
- **视觉复验**: `verified_via_view_file`

## 项目简介

Deterministic 1 MiB arena allocator benchmark measuring committed internal vs external fragmentation, adversarial sawtooth 4KiB burst OOM rates, and p50/p99 algorithmic step latency.

## 核心机制

O(1) per-page partial_pages and page_free_slots Slab allocator with fine size classes (32..2048B), coalescing Best-Fit FreeList, power-of-2 Binary Buddy, and deterministic sawtooth OOM stress workload.

## V2–V3 实测结果与验收结论

mixed_churn: Slab-4KiB int=26.7%, ext=0.8%, p99=3.0 vs FreeList-BestFit p99=56.4 vs Binary-Buddy ext=25.4%, p99=7.8; sawtooth_adversarial 4k_fail: Binary-Buddy 0.0% (p99=13.0) & Slab-4KiB 0.0% (p99=6.0) vs Bump 51.7% & FreeList-BestFit 54.2% (p99=520.0).

## V2 独立对抗评审整改摘要

- Fixed BLOCKER O(N) list scan in SlabAllocator.free to true O(1) per-page partial_pages + page_free_slots.
- Added finer size classes (32,48,64,...,2048), included partial-page slack in committed internal_frag, and added size<=0 and Buddy min_block guards.
- Separated burst_4k_fail_rate (denom=120) on deterministic sawtooth_adversarial (chart visually verified via view_file).

## 参考项目与文献

- https://users.cs.northwestern.edu/~pdinda/ics-s05/doc/dsa.pdf
- https://www.usenix.org/conference/usenix-summer-1994-technical-conference/slab-allocator-object-caching-kernel
- https://github.com/emeryberger/Hoard/blob/master/benchmarks/README
- https://github.com/microsoft/mimalloc
