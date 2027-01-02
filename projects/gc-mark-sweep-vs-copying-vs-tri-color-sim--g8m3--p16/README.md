# Garbage Collection Simulator: Mark-Sweep vs Cheney Copying vs Incremental Tri-Color

- **批次 / 槽位**: `20261230-g8m3` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/gc_sim.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Heap allocator and garbage collector simulator comparing STW Mark-Sweep, Cheney Semi-Space Copying, and Incremental Tri-Color Write-Barrier GC on pause latency and reclamation accuracy.

## 核心机制

Explicit Cheney forwarding pointer map, Dijkstra write-barrier tri-color marking, add_ref parent/child validation, and final-GC flush ensuring identical live-set preservation.

## V2–V3 实测结果与验收结论

All 3 collectors preserve exactly 20 live objects and reclaim 24000 bytes; max_pause_work: Cheney Copying 20, Incremental Tri-Color 44, Mark-Sweep STW 85.

## V2 独立对抗评审整改摘要

- Added add_ref parent/child existence validation and explicit Cheney forwarding pointer map.
- Added final-GC flush so all three collectors are compared on identical fully reclaimed post-workload state.

## 参考项目与文献

- https://github.com/kenfox/gc-viz
- https://github.com/nineonine/gcviz
- https://github.com/zig-utils/zig-gc
- https://github.com/rrozansk/Cheney-GC
- https://github.com/munificent/mark-sweep
