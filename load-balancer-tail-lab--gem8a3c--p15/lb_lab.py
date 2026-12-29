#!/usr/bin/env python3
"""Load Balancer Tail Latency Lab — Power-of-Two-Choices vs RR vs Random (Batch 5 P15 - Exploratory R&D)
Refutable Hypotheses:
  H1 (Heavy-Tailed Service Times): Under bimodal heavy-tailed job sizes (90% short 1.0, 10% heavy 15.0)
     at ~85% cluster utilization (M=16 servers, 10 seeds, N=15,000 arrivals), Power-of-Two-Choices
     JSQ(2) reduces p99 latency by >= 40% vs Random and >= 25% vs Round-Robin.
  H2 (Stale Queue Telemetry — Herd Effect): When queue-length telemetry is delayed by D=20 arrivals,
     naive full JSQ suffers a herd effect (p99 increases by >= 50% vs fresh JSQ), whereas JSQ(2)
     degrades significantly less than full JSQ under identical staleness.
"""
from __future__ import annotations

import json
import math
from collections import deque
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def simulate_cluster(
    policy: str,
    n_jobs: int = 15000,
    m_servers: int = 16,
    util: float = 0.85,
    stale_delay: int = 0,
    seed: int = 0,
) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    # Bimodal service times: 90% = 1.0, 10% = 15.0 -> mean = 2.4
    mean_s = 0.9 * 1.0 + 0.1 * 15.0
    lam = (m_servers * util) / mean_s
    interarrivals = rng.exponential(1.0 / lam, size=n_jobs)
    services = np.where(rng.random(n_jobs) < 0.10, 15.0, 1.0)

    # Track server finish times (exact FIFO work-conserving queue per server)
    # and current queue count via finish-time lists
    server_free_at = np.zeros(m_servers)
    queues: List[deque] = [deque() for _ in range(m_servers)]
    hist_qlen: deque = deque()
    latencies = np.zeros(n_jobs)
    t = 0.0
    rr_idx = 0

    for i in range(n_jobs):
        t += float(interarrivals[i])
        # Prune completed jobs to get true instantaneous queue length
        true_q = [0] * m_servers
        for s in range(m_servers):
            qs = queues[s]
            while qs and qs[0] <= t:
                qs.popleft()
            true_q[s] = len(qs)

        hist_qlen.append(true_q)
        if len(hist_qlen) > stale_delay + 1:
            hist_qlen.popleft()
        obs_q = hist_qlen[0] if stale_delay > 0 else true_q

        if policy == "random":
            chosen = int(rng.integers(0, m_servers))
        elif policy == "round_robin":
            chosen = rr_idx % m_servers
            rr_idx += 1
        elif policy == "jsq2":
            c1 = int(rng.integers(0, m_servers))
            c2 = int(rng.integers(0, m_servers - 1))
            if c2 >= c1:
                c2 += 1
            chosen = c1 if obs_q[c1] <= obs_q[c2] else c2
        elif policy == "jsq_full":
            min_q = min(obs_q)
            cands = [s for s, qv in enumerate(obs_q) if qv == min_q]
            chosen = int(cands[int(rng.integers(0, len(cands)))])
        else:
            raise ValueError(policy)

        start = max(t, server_free_at[chosen])
        finish = start + float(services[i])
        server_free_at[chosen] = finish
        queues[chosen].append(finish)
        latencies[i] = finish - t

    steady = latencies[2000:]
    return {
        "mean": float(np.mean(steady)),
        "p95": float(np.percentile(steady, 95)),
        "p99": float(np.percentile(steady, 99)),
    }


def run_benchmark(seeds: int = 10) -> Dict:
    fresh_policies = ["random", "round_robin", "jsq2", "jsq_full"]
    fresh: Dict[str, List[float]] = {p: [] for p in fresh_policies}
    stale_jsq2, stale_jsq = [], []

    for s in range(seeds):
        for p in fresh_policies:
            fresh[p].append(simulate_cluster(p, stale_delay=0, seed=100 + s)["p99"])
        stale_jsq2.append(simulate_cluster("jsq2", stale_delay=20, seed=100 + s)["p99"])
        stale_jsq.append(simulate_cluster("jsq_full", stale_delay=20, seed=100 + s)["p99"])

    summary = {
        "seeds": seeds,
        "m_servers": 16,
        "util": 0.85,
        "fresh_p99": {p: {"mean": round(float(np.mean(fresh[p])), 3), "std": round(float(np.std(fresh[p])), 3)} for p in fresh_policies},
        "stale_D20_p99": {
            "jsq2": {"mean": round(float(np.mean(stale_jsq2)), 3), "std": round(float(np.std(stale_jsq2)), 3)},
            "jsq_full": {"mean": round(float(np.mean(stale_jsq)), 3), "std": round(float(np.std(stale_jsq)), 3)},
        },
        "jsq2_reduction_vs_random_pct": round(100.0 * (1.0 - np.mean(fresh["jsq2"]) / np.mean(fresh["random"])), 2),
        "jsq2_reduction_vs_rr_pct": round(100.0 * (1.0 - np.mean(fresh["jsq2"]) / np.mean(fresh["round_robin"])), 2),
        "stale_jsq_increase_pct": round(100.0 * (np.mean(stale_jsq) / np.mean(fresh["jsq_full"]) - 1.0), 2),
        "stale_jsq2_increase_pct": round(100.0 * (np.mean(stale_jsq2) / np.mean(fresh["jsq2"]) - 1.0), 2),
    }

    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.3), dpi=130)
    labels = ["Random", "Round-Robin", "JSQ(2) / P2C", "Full JSQ"]
    vals = [summary["fresh_p99"][p]["mean"] for p in fresh_policies]
    errs = [summary["fresh_p99"][p]["std"] for p in fresh_policies]
    ax1.bar(labels, vals, yerr=errs, color=["#dc2626", "#d97706", "#2563eb", "#059669"], capsize=4)
    ax1.set_ylabel("p99 Latency (time units)")
    ax1.set_title("Fresh Telemetry (M=16, 85% Util, Heavy-Tail)")
    ax1.grid(True, axis="y", alpha=0.3)

    ax2.bar(["JSQ(2) Fresh", "JSQ(2) Stale D=20", "Full JSQ Fresh", "Full JSQ Stale D=20"],
            [summary["fresh_p99"]["jsq2"]["mean"], summary["stale_D20_p99"]["jsq2"]["mean"],
             summary["fresh_p99"]["jsq_full"]["mean"], summary["stale_D20_p99"]["jsq_full"]["mean"]],
            color=["#3b82f6", "#1d4ed8", "#10b981", "#dc2626"])
    ax2.set_ylabel("p99 Latency (time units)")
    ax2.set_title("Stale Telemetry Herd Effect (D=20 Arrivals)")
    ax2.tick_params(axis="x", labelsize=8)
    ax2.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "lb_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_benchmark(10), indent=2))
