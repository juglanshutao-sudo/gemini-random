#!/usr/bin/env python3
"""TCP Congestion Control Lab — Reno (AIMD) vs Vegas (Delay-Based) & Coexistence (Batch 4 P15 - Exploratory R&D)
Refutable Hypotheses:
  H1 (Solo Bufferbloat): On a clean bottleneck link (BDP=40 pkts, buffer=60 pkts), solo TCP Vegas
     maintains >= 60% lower mean queueing delay than solo TCP Reno while achieving >= 90% link utilization.
  H2 (Coexistence Starvation): When 1 Vegas flow competes head-to-head with 1 Reno flow on the same
     FIFO bottleneck, Vegas backs off as Reno fills the queue, receiving < 30% throughput share.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def simulate_link(flows_spec: List[str], rounds: int = 250, bdp: float = 40.0, buf_cap: float = 60.0,
                  rand_loss: float = 0.0, seed: int = 1) -> Dict:
    rng = np.random.default_rng(seed)
    n = len(flows_spec)
    cwnd = [2.0] * n
    ssthresh = [32.0] * n
    base_rtt = 1.0
    delivered = [0.0] * n
    q_hist = []

    for _ in range(rounds):
        total_in = sum(cwnd)
        queue = max(0.0, total_in - bdp)
        overflow = queue > buf_cap
        eff_queue = min(queue, buf_cap)
        rtt = base_rtt + eff_queue / bdp
        q_hist.append(eff_queue)

        # Share bottleneck capacity proportional to cwnd
        scale = min(1.0, bdp / max(1e-9, total_in))
        for i, algo in enumerate(flows_spec):
            loss = overflow or (rng.random() < rand_loss)
            sent = cwnd[i] * scale * (0.5 if loss else 1.0)
            delivered[i] += sent

            if algo == "Reno":
                if loss:
                    ssthresh[i] = max(2.0, cwnd[i] / 2.0)
                    cwnd[i] = ssthresh[i]
                elif cwnd[i] < ssthresh[i]:
                    cwnd[i] = min(ssthresh[i], cwnd[i] * 2.0)
                else:
                    cwnd[i] += 1.0
            elif algo == "Vegas":
                # Expected vs actual rate (Brakmo & Peterson 1994)
                expected = cwnd[i] / base_rtt
                actual = cwnd[i] / rtt
                diff = (expected - actual) * base_rtt  # packets queued by this flow
                alpha, beta = 2.0, 4.0
                if loss:
                    cwnd[i] = max(2.0, cwnd[i] * 0.75)
                elif diff < alpha:
                    cwnd[i] += 1.0
                elif diff > beta:
                    cwnd[i] = max(2.0, cwnd[i] - 1.0)
            cwnd[i] = max(2.0, min(bdp + buf_cap + 20.0, cwnd[i]))

    total_cap = bdp * rounds
    return {
        "utilization": sum(delivered) / total_cap,
        "mean_queue_pkts": float(np.mean(q_hist)),
        "shares": [d / max(1e-9, sum(delivered)) for d in delivered],
        "q_hist": q_hist,
    }


def run_benchmark(out_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = list(range(1, 11))

    def avg_runs(spec, rand_loss=0.0):
        runs = [simulate_link(spec, rand_loss=rand_loss, seed=s) for s in seeds]
        return {
            "mean_util_pct": round(float(np.mean([r["utilization"] for r in runs]) * 100.0), 2),
            "mean_queue_pkts": round(float(np.mean([r["mean_queue_pkts"] for r in runs])), 2),
            "std_queue_pkts": round(float(np.std([r["mean_queue_pkts"] for r in runs], ddof=1)), 2),
            "mean_shares_pct": [round(float(np.mean([r["shares"][i] for r in runs]) * 100.0), 2) for i in range(len(spec))],
            "q_curve": np.mean([r["q_hist"] for r in runs], axis=0),
        }

    solo_reno = avg_runs(["Reno"], rand_loss=0.0)
    solo_vegas = avg_runs(["Vegas"], rand_loss=0.0)
    loss_reno = avg_runs(["Reno"], rand_loss=0.02)
    loss_vegas = avg_runs(["Vegas"], rand_loss=0.02)
    coexist = avg_runs(["Reno", "Vegas"], rand_loss=0.0)

    q_red = (1.0 - solo_vegas["mean_queue_pkts"] / max(1e-9, solo_reno["mean_queue_pkts"])) * 100.0
    vegas_share = coexist["mean_shares_pct"][1]

    summary = {
        "seeds": len(seeds),
        "solo_reno_clean": {k: v for k, v in solo_reno.items() if k != "q_curve"},
        "solo_vegas_clean": {k: v for k, v in solo_vegas.items() if k != "q_curve"},
        "solo_reno_loss2pct": {k: v for k, v in loss_reno.items() if k != "q_curve"},
        "solo_vegas_loss2pct": {k: v for k, v in loss_vegas.items() if k != "q_curve"},
        "coexist_reno_vs_vegas": {k: v for k, v in coexist.items() if k != "q_curve"},
        "hypothesis_check": {
            "vegas_queue_reduction_pct": round(q_red, 2),
            "vegas_solo_util_pct": solo_vegas["mean_util_pct"],
            "h1_vegas_cuts_bufferbloat_ge_60pct": bool(q_red >= 60.0 and solo_vegas["mean_util_pct"] >= 90.0),
            "coexist_vegas_share_pct": vegas_share,
            "h2_vegas_starved_below_30pct": bool(vegas_share < 30.0),
        },
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6), dpi=150)
    axes[0].plot(solo_reno["q_curve"], label=f"Solo Reno (mean={solo_reno['mean_queue_pkts']} pkts)", color="#dc2626", lw=2)
    axes[0].plot(solo_vegas["q_curve"], label=f"Solo Vegas (mean={solo_vegas['mean_queue_pkts']} pkts)", color="#059669", lw=2)
    axes[0].set_title("Solo Bottleneck Queueing Delay (Clean Link)", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("RTT Round")
    axes[0].set_ylabel("Queue Occupancy (Packets)")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(fontsize=9)

    labels = ["Solo Reno\n(Clean)", "Solo Vegas\n(Clean)", "Coexist:\nReno Share", "Coexist:\nVegas Share"]
    vals = [solo_reno["mean_util_pct"], solo_vegas["mean_util_pct"], coexist["mean_shares_pct"][0], coexist["mean_shares_pct"][1]]
    cols = ["#dc2626", "#059669", "#ef4444", "#10b981"]
    axes[1].bar(labels, vals, color=cols, width=0.55)
    axes[1].set_ylim(0, 108)
    axes[1].set_ylabel("Utilization / Throughput Share (%)")
    axes[1].set_title("Utilization & Coexistence Fairness Trap", fontsize=11, fontweight="bold")
    axes[1].grid(True, axis="y", alpha=0.25)

    fig.suptitle("TCP Congestion Control: Reno (Loss-Based) vs Vegas (Delay-Based)", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "tcp_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    res = run_benchmark(Path(__file__).parent / "results")
    print(json.dumps(res["hypothesis_check"], indent=2))
