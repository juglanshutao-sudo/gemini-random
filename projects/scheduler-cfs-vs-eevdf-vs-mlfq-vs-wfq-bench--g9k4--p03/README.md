# CPU Scheduler Benchmark: Round-Robin vs MLFQ vs CFS vs EEVDF vs WFQ

- **批次 / 槽位**: `20261230-g9k4` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

10-seed discrete-event CPU scheduler simulator comparing RR, MLFQ, CFS, EEVDF, and WFQ on interactive tail latency (p50/p99), weighted Jain fairness, and context-switch overhead.

## 核心机制

Five-policy event-driven scheduler featuring WFQ virtual finish time, EEVDF latched virtual deadline eligibility, CFS monotonic min_vruntime with proportional slices, symmetric wakeup preemption, and 150 interactive tasks x 10 seeds.

## V2–V3 实测结果与验收结论

150 interactive tasks x 10 seeds: interactive_plus_hogs WFQ p50=4.0, p99=44.4, jain=0.828, ctx=360 vs MLFQ p99=69.3, RR p99=84.1, CFS p99=118.7 (ctx=513), EEVDF p99=167.8 (jain=0.838, ctx=301); latency_sensitive_slices WFQ p99=24.6 (jain=0.989) vs MLFQ 86.4, CFS 95.8 (ctx=565), RR 103.8, EEVDF 122.7 (ctx=300, 47% fewer context switches than CFS).

## V2 独立对抗评审整改摘要

- Added WFQ policy (5 policies matching slug) and fixed EEVDF drifting virtual deadline via latched_dl.
- Enforced CFS monotonic min_vruntime, proportional time slices, and symmetric wakeup preemption across policies.
- Scaled to 150 interactive tasks x 10 seeds (ddof=1) with input guards; visually verified updated 5-policy chart via view_file.

## 参考项目与文献

- https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf
- https://docs.kernel.org/scheduler/sched-design-CFS.html
- https://docs.kernel.org/scheduler/sched-eevdf.html
- https://os-gei-udl-2526-105012.github.io/course/readings/eevdf.pdf
- https://lwn.net/Articles/969504/
