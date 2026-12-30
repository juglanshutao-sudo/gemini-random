"""Discrete-event CPU scheduler benchmark: RR vs MLFQ vs Linux CFS vs Linux EEVDF."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class TaskSpec:
    tid: int
    arrival: int
    burst: int
    weight: float
    req_slice: int
    is_interactive: bool


def generate_workload(kind: str, seed: int = 0) -> list[TaskSpec]:
    rng = np.random.default_rng(seed)
    tasks: list[TaskSpec] = []
    if kind == "interactive_plus_hogs":
        # 12 heavy CPU-bound batch hogs arrive early + 60 interactive short tasks arrive over time
        for i in range(12):
            w = float(rng.choice([1.0, 2.0, 4.0]))
            tasks.append(TaskSpec(tid=i, arrival=int(rng.integers(0, 20)), burst=int(rng.integers(40, 80)), weight=w, req_slice=8, is_interactive=False))
        for j in range(60):
            tid = 12 + j
            w = float(rng.choice([1.0, 2.0]))
            tasks.append(TaskSpec(tid=tid, arrival=int(rng.integers(0, 500)), burst=int(rng.integers(1, 4)), weight=w, req_slice=2, is_interactive=True))
    elif kind == "latency_sensitive_slices":
        # 10 long-slice batch tasks (req_slice=16) + 50 latency-critical short-slice tasks (req_slice=2)
        for i in range(10):
            tasks.append(TaskSpec(tid=i, arrival=int(rng.integers(0, 15)), burst=int(rng.integers(50, 90)), weight=1.0, req_slice=16, is_interactive=False))
        for j in range(50):
            tid = 10 + j
            tasks.append(TaskSpec(tid=tid, arrival=int(rng.integers(5, 450)), burst=int(rng.integers(2, 4)), weight=1.0, req_slice=2, is_interactive=True))
    else:
        raise ValueError(f"Unknown workload: {kind}")
    tasks.sort(key=lambda t: (t.arrival, t.tid))
    return tasks


def simulate_scheduler(policy: str, tasks: list[TaskSpec]) -> dict:
    if policy not in {"RR", "MLFQ", "CFS", "EEVDF"}:
        raise ValueError(f"Unknown policy: {policy}")
    if not tasks:
        raise ValueError("Task list cannot be empty")

    # Per-task runtime state
    rem = {t.tid: t.burst for t in tasks}
    first_run = {}
    finish = {}
    vruntime = {t.tid: 0.0 for t in tasks}
    v_elig = {t.tid: 0.0 for t in tasks}
    mlfq_level = {t.tid: 0 for t in tasks}
    mlfq_quanta = [2, 4, 8]
    mlfq_used_in_level = {t.tid: 0 for t in tasks}

    by_id = {t.tid: t for t in tasks}
    pending = sorted(tasks, key=lambda t: (t.arrival, t.tid))
    p_idx = 0
    ready: list[int] = []

    now = 0
    V_global = 0.0  # Global virtual time for EEVDF
    ctx_switches = 0
    last_tid = None
    last_boost = 0

    def admit(up_to: int):
        nonlocal p_idx
        while p_idx < len(pending) and pending[p_idx].arrival <= up_to:
            t = pending[p_idx]
            p_idx += 1
            if policy == "CFS":
                min_v = min((vruntime[x] for x in ready), default=V_global)
                vruntime[t.tid] = min_v
            elif policy == "EEVDF":
                vruntime[t.tid] = V_global
                v_elig[t.tid] = V_global
            ready.append(t.tid)

    while p_idx < len(pending) or ready:
        if not ready:
            now = pending[p_idx].arrival
            admit(now)

        if policy == "MLFQ" and now - last_boost >= 50:
            for tid in ready:
                mlfq_level[tid] = 0
                mlfq_used_in_level[tid] = 0
            last_boost = now

        # Select next task & time slice
        if policy == "RR":
            tid = ready.pop(0)
            q = 4
        elif policy == "MLFQ":
            best_lvl = min(mlfq_level[x] for x in ready)
            for idx_r, x in enumerate(ready):
                if mlfq_level[x] == best_lvl:
                    tid = ready.pop(idx_r)
                    break
            q = mlfq_quanta[best_lvl]
        elif policy == "CFS":
            tid = min(ready, key=lambda x: (vruntime[x], x))
            ready.remove(tid)
            q = 2
        else:  # EEVDF
            # Eligible tasks have v_elig <= V_global (lag >= 0); fallback to min v_elig if numeric drift
            eligible = [x for x in ready if v_elig[x] <= V_global + 1e-9]
            pool = eligible if eligible else ready
            # Virtual deadline = v_elig + req_slice / weight
            tid = min(pool, key=lambda x: (v_elig[x] + by_id[x].req_slice / by_id[x].weight, x))
            ready.remove(tid)
            q = by_id[tid].req_slice

        if last_tid is not None and last_tid != tid:
            ctx_switches += 1
        last_tid = tid

        if tid not in first_run:
            first_run[tid] = now

        run_len = min(q, rem[tid])
        # Advance tick-by-tick so newly arriving tasks are admitted at exact arrival times
        for _ in range(run_len):
            total_w = by_id[tid].weight + sum(by_id[x].weight for x in ready)
            V_global += 1.0 / max(total_w, 1e-9)
            now += 1
            rem[tid] -= 1
            vruntime[tid] += 1.0 / by_id[tid].weight
            v_elig[tid] = vruntime[tid]
            prev_ready_len = len(ready)
            admit(now)
            if rem[tid] == 0:
                break
            # Linux EEVDF wakeup preemption: if a newly admitted eligible task has an earlier virtual deadline
            if policy == "EEVDF" and len(ready) > prev_ready_len:
                cur_dl = v_elig[tid] + by_id[tid].req_slice / by_id[tid].weight
                if any(v_elig[x] <= V_global + 1e-9 and (v_elig[x] + by_id[x].req_slice / by_id[x].weight) < cur_dl for x in ready):
                    break

        if rem[tid] == 0:
            finish[tid] = now
        else:
            if policy == "MLFQ":
                mlfq_used_in_level[tid] += run_len
                if mlfq_used_in_level[tid] >= mlfq_quanta[mlfq_level[tid]] and mlfq_level[tid] < 2:
                    mlfq_level[tid] += 1
                    mlfq_used_in_level[tid] = 0
            ready.append(tid)

    inter_resp = [first_run[t.tid] - t.arrival for t in tasks if t.is_interactive]
    inter_turn = [finish[t.tid] - t.arrival for t in tasks if t.is_interactive]
    # Weighted slowdown fairness (Jain's index on normalized throughput weight / turnaround)
    rates = np.array([(t.burst / t.weight) / max(1.0, float(finish[t.tid] - t.arrival)) for t in tasks if not t.is_interactive])
    jain = float((np.sum(rates) ** 2) / (len(rates) * np.sum(rates ** 2))) if len(rates) > 0 else 1.0

    return {
        "policy": policy,
        "inter_resp_p50": float(np.percentile(inter_resp, 50)),
        "inter_resp_p99": float(np.percentile(inter_resp, 99)),
        "inter_turn_p50": float(np.percentile(inter_turn, 50)),
        "inter_turn_p99": float(np.percentile(inter_turn, 99)),
        "hog_jain_fairness": jain,
        "ctx_switches": int(ctx_switches),
        "makespan": int(now),
    }
