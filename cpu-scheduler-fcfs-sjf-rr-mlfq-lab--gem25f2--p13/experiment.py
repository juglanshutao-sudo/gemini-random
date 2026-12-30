#!/usr/bin/env python3
"""
Exploratory Lab P13: CPU Scheduling (FCFS vs Non-Preemptive SJF vs Round-Robin vs 3-Queue MLFQ).
Evaluates mean turnaround time and P95 response time across 12 fixed seeds on heavy-tailed
interactive + batch workloads.
"""

from __future__ import annotations

import argparse
import gc
import json
import random
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [307 + i * 29 for i in range(12)]
N_JOBS = 180


@dataclass(frozen=True)
class Job:
    jid: int
    arrival: int
    burst: int


def gen_workload(seed: int, n: int) -> List[Job]:
    rng = random.Random(seed)
    t = 0
    jobs: List[Job] = []
    for i in range(n):
        # Mean inter-arrival 8.5 ticks vs mean burst 13.5 ticks => overloaded regime (rho ~ 1.59) to stress tail latency
        t += rng.randint(1, 16)
        if rng.random() < 0.75:
            burst = rng.randint(1, 5)     # Short interactive
        else:
            burst = rng.randint(25, 65)   # Long CPU-bound batch
        jobs.append(Job(i, t, burst))
    return jobs


def eval_metrics(jobs: List[Job], first_run: Dict[int, int], finish: Dict[int, int]) -> Tuple[float, float]:
    turnarounds = [finish[j.jid] - j.arrival for j in jobs]
    responses = [first_run[j.jid] - j.arrival for j in jobs]
    return float(np.mean(turnarounds)), float(np.percentile(responses, 95))


def sim_fcfs(jobs: List[Job]) -> Tuple[float, float]:
    t = 0
    first_run: Dict[int, int] = {}
    finish: Dict[int, int] = {}
    for j in jobs:
        if t < j.arrival:
            t = j.arrival
        first_run[j.jid] = t
        t += j.burst
        finish[j.jid] = t
    return eval_metrics(jobs, first_run, finish)


def sim_sjf(jobs: List[Job]) -> Tuple[float, float]:
    pending = list(jobs)
    ready: List[Job] = []
    t = 0
    idx = 0
    first_run: Dict[int, int] = {}
    finish: Dict[int, int] = {}
    while idx < len(pending) or ready:
        if not ready and t < pending[idx].arrival:
            t = pending[idx].arrival
        while idx < len(pending) and pending[idx].arrival <= t:
            ready.append(pending[idx])
            idx += 1
        ready.sort(key=lambda j: (j.burst, j.arrival, j.jid))
        cur = ready.pop(0)
        first_run[cur.jid] = t
        t += cur.burst
        finish[cur.jid] = t
    return eval_metrics(jobs, first_run, finish)


def sim_rr(jobs: List[Job], quantum: int = 4) -> Tuple[float, float]:
    rem = {j.jid: j.burst for j in jobs}
    first_run: Dict[int, int] = {}
    finish: Dict[int, int] = {}
    q: deque[Job] = deque()
    t = 0
    idx = 0
    while idx < len(jobs) or q:
        if not q and t < jobs[idx].arrival:
            t = jobs[idx].arrival
        while idx < len(jobs) and jobs[idx].arrival <= t:
            q.append(jobs[idx])
            idx += 1
        cur = q.popleft()
        if cur.jid not in first_run:
            first_run[cur.jid] = t
        run = min(quantum, rem[cur.jid])
        t += run
        rem[cur.jid] -= run
        while idx < len(jobs) and jobs[idx].arrival <= t:
            q.append(jobs[idx])
            idx += 1
        if rem[cur.jid] > 0:
            q.append(cur)
        else:
            finish[cur.jid] = t
    return eval_metrics(jobs, first_run, finish)


def sim_mlfq(jobs: List[Job], quanta: Tuple[int, int, int] = (2, 6, 16), boost_period: int = 120) -> Tuple[float, float]:
    rem = {j.jid: j.burst for j in jobs}
    first_run: Dict[int, int] = {}
    finish: Dict[int, int] = {}
    queues: List[deque[Job]] = [deque(), deque(), deque()]
    t = 0
    next_boost = boost_period
    idx = 0
    while idx < len(jobs) or any(queues):
        if not any(queues) and t < jobs[idx].arrival:
            t = jobs[idx].arrival
            while next_boost <= t:
                next_boost += boost_period
        while idx < len(jobs) and jobs[idx].arrival <= t:
            queues[0].append(jobs[idx])
            idx += 1
        if t >= next_boost:
            for lvl in (1, 2):
                while queues[lvl]:
                    queues[0].append(queues[lvl].popleft())
            while next_boost <= t:
                next_boost += boost_period
        lvl = 0 if queues[0] else (1 if queues[1] else 2)
        cur = queues[lvl].popleft()
        if cur.jid not in first_run:
            first_run[cur.jid] = t
        run = min(quanta[lvl], rem[cur.jid])
        t += run
        rem[cur.jid] -= run
        while idx < len(jobs) and jobs[idx].arrival <= t:
            queues[0].append(jobs[idx])
            idx += 1
        if rem[cur.jid] > 0:
            next_lvl = min(2, lvl + 1)
            queues[next_lvl].append(cur)
        else:
            finish[cur.jid] = t
    return eval_metrics(jobs, first_run, finish)


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    algos = {"FCFS": sim_fcfs, "SJF": sim_sjf, "RR(q=4)": sim_rr, "MLFQ(3Q)": sim_mlfq}
    gc.collect()

    ta_raw: Dict[str, List[float]] = {a: [] for a in algos}
    p95_raw: Dict[str, List[float]] = {a: [] for a in algos}

    for s in SEEDS:
        wl = gen_workload(s, N_JOBS)
        for aname, afn in algos.items():
            ta, p95 = afn(wl)
            ta_raw[aname].append(ta)
            p95_raw[aname].append(p95)

    summary: Dict[str, Dict[str, float]] = {}
    for aname in algos:
        ta_arr = np.array(ta_raw[aname])
        p95_arr = np.array(p95_raw[aname])
        summary[aname] = {
            "turnaround_mean": round(float(ta_arr.mean()), 2),
            "turnaround_std": round(float(ta_arr.std(ddof=1)), 2),
            "p95_response_mean": round(float(p95_arr.mean()), 2),
            "p95_response_std": round(float(p95_arr.std(ddof=1)), 2),
        }

    # Falsifiable criteria
    mlfq_p95 = summary["MLFQ(3Q)"]["p95_response_mean"]
    fcfs_p95 = summary["FCFS"]["p95_response_mean"]
    sjf_p95 = summary["SJF"]["p95_response_mean"]
    mlfq_ta = summary["MLFQ(3Q)"]["turnaround_mean"]
    sjf_ta = summary["SJF"]["turnaround_mean"]
    fcfs_ta = summary["FCFS"]["turnaround_mean"]

    h1_p95_vs_fcfs = mlfq_p95 <= 0.40 * fcfs_p95
    h2_p95_vs_sjf = mlfq_p95 <= 0.40 * sjf_p95
    h3_ta_close_sjf = (mlfq_ta <= 1.25 * sjf_ta) and (mlfq_ta < fcfs_ta)

    checks = {
        "H1_mlfq_p95_cut_60pct_vs_fcfs": h1_p95_vs_fcfs,
        "H2_mlfq_p95_cut_60pct_vs_sjf": h2_p95_vs_sjf,
        "H3_mlfq_ta_within_25pct_of_sjf_and_under_fcfs": h3_ta_close_sjf,
        "mlfq_vs_fcfs_p95_reduction_pct": round((1.0 - mlfq_p95 / fcfs_p95) * 100.0, 2),
        "mlfq_vs_sjf_p95_reduction_pct": round((1.0 - mlfq_p95 / sjf_p95) * 100.0, 2),
        "mlfq_vs_sjf_ta_ratio": round(mlfq_ta / sjf_ta, 3),
    }

    if h1_p95_vs_fcfs and h2_p95_vs_sjf and h3_ta_close_sjf:
        verdict, verdict_en = "成立", "Supported"
    elif h1_p95_vs_fcfs or h2_p95_vs_sjf or h3_ta_close_sjf:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    results = {
        "experiment": "CPU Scheduling: FCFS vs SJF vs Round-Robin vs 3-Queue MLFQ",
        "seeds": SEEDS,
        "parameters": {"n_jobs": N_JOBS, "interactive_ratio": 0.75, "mlfq_quanta": [2, 6, 16], "boost_period": 120},
        "hypothesis": "3-Queue MLFQ cuts P95 response time by >=60% vs both FCFS and Non-Preemptive SJF while keeping mean turnaround within 25% of SJF and strictly below FCFS.",
        "checks": checks,
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["FCFS", "SJF", "RR(q=4)", "MLFQ(3Q)"]
    colors = ["#ef4444", "#f59e0b", "#0284c7", "#059669"]

    for ax, (mkey, skey, ylabel, title) in zip(
        axes,
        [
            ("turnaround_mean", "turnaround_std", "Mean Turnaround Time (ticks)", "Mean Turnaround Time (Lower is Better)"),
            ("p95_response_mean", "p95_response_std", "P95 Response Time (ticks)", "P95 Tail Response Time (Lower is Better)"),
        ],
    ):
        means = [summary[n][mkey] for n in names]
        stds = [summary[n][skey] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=10, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=10)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(means) + max(stds) + max(means) * 0.25)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for bar, m, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + sd + max(means) * 0.03, f"{m:.1f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    fig.suptitle(f"CPU Scheduler 12-Seed Benchmark (N={N_JOBS} Heavy-Tailed Jobs) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    jobs = [Job(0, 0, 10), Job(1, 1, 2), Job(2, 2, 2)]
    ta_fcfs, p95_fcfs = sim_fcfs(jobs)
    ta_mlfq, p95_mlfq = sim_mlfq(jobs)
    assert p95_mlfq < p95_fcfs
    assert ta_mlfq < ta_fcfs
    print("[PASS] P13 CPU scheduler self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P13 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
