"""Discrete-event CPU scheduler benchmark: RR vs MLFQ vs WFQ vs Linux CFS vs Linux EEVDF (V2)."""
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
        for i in range(10):
            w = float(rng.choice([1.0, 2.0, 4.0]))
            tasks.append(TaskSpec(tid=i, arrival=int(rng.integers(0, 15)), burst=int(rng.integers(50, 90)), weight=w, req_slice=8, is_interactive=False))
        for j in range(150):
            tid = 10 + j
            w = float(rng.choice([1.0, 2.0]))
            tasks.append(TaskSpec(tid=tid, arrival=int(rng.integers(0, 700)), burst=int(rng.integers(1, 4)), weight=w, req_slice=2, is_interactive=True))
    elif kind == "latency_sensitive_slices":
        for i in range(10):
            tasks.append(TaskSpec(tid=i, arrival=int(rng.integers(0, 15)), burst=int(rng.integers(50, 90)), weight=1.0, req_slice=16, is_interactive=False))
        for j in range(150):
            tid = 10 + j
            tasks.append(TaskSpec(tid=tid, arrival=int(rng.integers(5, 700)), burst=int(rng.integers(2, 4)), weight=1.0, req_slice=2, is_interactive=True))
    else:
        raise ValueError(f"Unknown workload: {kind}")
    tasks.sort(key=lambda t: (t.arrival, t.tid))
    return tasks


def simulate_scheduler(policy: str, tasks: list[TaskSpec]) -> dict:
    if policy not in {"RR", "MLFQ", "WFQ", "CFS", "EEVDF"}:
        raise ValueError(f"Unknown policy: {policy}")
    if not tasks:
        raise ValueError("Task list cannot be empty")
    seen_tids = set()
    for t in tasks:
        if t.tid in seen_tids:
            raise ValueError(f"Duplicate tid: {t.tid}")
        seen_tids.add(t.tid)
        if t.arrival < 0 or t.burst <= 0 or t.weight <= 0 or t.req_slice <= 0:
            raise ValueError(f"Invalid TaskSpec: {t}")

    rem = {t.tid: t.burst for t in tasks}
    first_run = {}
    finish = {}
    vruntime = {t.tid: 0.0 for t in tasks}
    v_elig = {t.tid: 0.0 for t in tasks}
    wfq_finish = {t.tid: 0.0 for t in tasks}
    mlfq_level = {t.tid: 0 for t in tasks}
    mlfq_quanta = [2, 4, 8]
    mlfq_used = {t.tid: 0 for t in tasks}

    by_id = {t.tid: t for t in tasks}
    pending = sorted(tasks, key=lambda t: (t.arrival, t.tid))
    p_idx = 0
    ready: list[int] = []

    now = 0
    V_global = 0.0
    cfs_min_vruntime = 0.0
    ctx_switches = 0
    last_tid = None
    last_boost = 0
    running_tid = None

    def admit(up_to: int):
        nonlocal p_idx, cfs_min_vruntime
        while p_idx < len(pending) and pending[p_idx].arrival <= up_to:
            t = pending[p_idx]
            p_idx += 1
            if policy == "CFS":
                active_vs = [vruntime[x] for x in ready]
                if running_tid is not None:
                    active_vs.append(vruntime[running_tid])
                cfs_min_vruntime = max(cfs_min_vruntime, min(active_vs) if active_vs else cfs_min_vruntime)
                vruntime[t.tid] = cfs_min_vruntime
            elif policy == "EEVDF":
                vruntime[t.tid] = V_global
                v_elig[t.tid] = V_global
            elif policy == "WFQ":
                wfq_finish[t.tid] = V_global + t.req_slice / t.weight
            ready.append(t.tid)

    while p_idx < len(pending) or ready:
        if not ready:
            now = pending[p_idx].arrival
            admit(now)

        if policy == "MLFQ" and now - last_boost >= 50:
            for tid in ready:
                mlfq_level[tid] = 0
                mlfq_used[tid] = 0
            last_boost = now

        if policy == "RR":
            tid = ready.pop(0); q = 4
        elif policy == "MLFQ":
            best_lvl = min(mlfq_level[x] for x in ready)
            for idx_r, x in enumerate(ready):
                if mlfq_level[x] == best_lvl:
                    tid = ready.pop(idx_r); break
            q = mlfq_quanta[best_lvl]
        elif policy == "WFQ":
            tid = min(ready, key=lambda x: (wfq_finish[x], x))
            ready.remove(tid)
            q = min(by_id[tid].req_slice, 4)
        elif policy == "CFS":
            tid = min(ready, key=lambda x: (vruntime[x], x))
            ready.remove(tid)
            total_w = by_id[tid].weight + sum(by_id[x].weight for x in ready)
            q = max(2, int(round(12.0 * by_id[tid].weight / max(total_w, 1e-9))))
        else:  # EEVDF
            eligible = [x for x in ready if v_elig[x] <= V_global + 1e-9]
            pool = eligible if eligible else ready
            tid = min(pool, key=lambda x: (v_elig[x] + by_id[x].req_slice / by_id[x].weight, x))
            ready.remove(tid)
            q = by_id[tid].req_slice

        running_tid = tid
        latched_dl = v_elig[tid] + by_id[tid].req_slice / by_id[tid].weight

        if last_tid is not None and last_tid != tid:
            ctx_switches += 1
        last_tid = tid
        if tid not in first_run:
            first_run[tid] = now

        run_len = min(q, rem[tid])
        for _ in range(run_len):
            total_w = by_id[tid].weight + sum(by_id[x].weight for x in ready)
            V_global += 1.0 / max(total_w, 1e-9)
            now += 1
            rem[tid] -= 1
            vruntime[tid] += 1.0 / by_id[tid].weight
            v_elig[tid] = vruntime[tid]
            prev_len = len(ready)
            admit(now)
            if rem[tid] == 0:
                break
            # Symmetric wakeup preemption for EEVDF (latched virtual deadline) & MLFQ (higher priority)
            if len(ready) > prev_len:
                if policy == "EEVDF" and any(v_elig[x] <= V_global + 1e-9 and (v_elig[x] + by_id[x].req_slice / by_id[x].weight) < latched_dl for x in ready):
                    break
                if policy == "MLFQ" and any(mlfq_level[x] < mlfq_level[tid] for x in ready):
                    break

        running_tid = None
        if rem[tid] == 0:
            finish[tid] = now
        else:
            if policy == "MLFQ":
                mlfq_used[tid] += run_len
                if mlfq_used[tid] >= mlfq_quanta[mlfq_level[tid]] and mlfq_level[tid] < 2:
                    mlfq_level[tid] += 1
                    mlfq_used[tid] = 0
            elif policy == "WFQ":
                wfq_finish[tid] = max(V_global, wfq_finish[tid]) + by_id[tid].req_slice / by_id[tid].weight
            ready.append(tid)

    inter_resp = [first_run[t.tid] - t.arrival for t in tasks if t.is_interactive]
    inter_turn = [finish[t.tid] - t.arrival for t in tasks if t.is_interactive]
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
