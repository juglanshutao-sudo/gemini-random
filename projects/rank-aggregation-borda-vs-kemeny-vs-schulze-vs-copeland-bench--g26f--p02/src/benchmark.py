"""Benchmark Borda vs Copeland vs Schulze vs Exact Kemeny-Young."""
from __future__ import annotations
import json
import pathlib
import random
import statistics
import time
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .methods import (
    borda_rank,
    build_condorcet_trap_profile,
    condorcet_winner,
    copeland_rank,
    kemeny_exact_dp,
    kendall_tau_distance,
    pairwise_matrix,
    sample_mallows_profile,
    schulze_rank,
    total_kendall_distance,
)


def run_benchmark(out_dir: pathlib.Path) -> Dict:
    regimes = [
        ("mallows_phi_0.2", 0.2),
        ("mallows_phi_0.5", 0.5),
        ("mallows_phi_0.8", 0.8),
        ("condorcet_trap", None),
    ]
    m_fixed = 8
    n_voters = 101
    n_trials = 25
    methods = ["borda", "copeland", "schulze", "kemeny"]

    regime_stats: Dict[str, Dict] = {}
    for rname, phi in regimes:
        excess_pct = {k: [] for k in methods}
        cw_preserve = {k: 0 for k in methods}
        cw_total = 0
        gt_kt = {k: [] for k in methods}

        for seed in range(n_trials):
            rng = random.Random(260200 + seed * 17)
            if phi is not None:
                rankings, pi0 = sample_mallows_profile(m_fixed, n_voters, phi, rng)
            else:
                rankings = build_condorcet_trap_profile(m_fixed, n_voters, rng)
                pi0 = list(range(m_fixed))

            d = pairwise_matrix(rankings, m_fixed)
            cw = condorcet_winner(d)
            if cw is not None:
                cw_total += 1

            k_order, k_cost = kemeny_exact_dp(d)
            outputs = {
                "borda": borda_rank(rankings, m_fixed),
                "copeland": copeland_rank(d),
                "schulze": schulze_rank(d),
                "kemeny": k_order,
            }
            for k, order in outputs.items():
                cost = total_kendall_distance(order, d)
                rel_excess = ((cost - k_cost) / max(k_cost, 1)) * 100.0
                excess_pct[k].append(rel_excess)
                if cw is not None and order[0] == cw:
                    cw_preserve[k] += 1
                gt_kt[k].append(kendall_tau_distance(order, pi0))

        regime_stats[rname] = {
            "cw_instances": cw_total,
            "methods": {
                k: {
                    "mean_excess_kt_pct": round(float(statistics.mean(excess_pct[k])), 4),
                    "median_excess_kt_pct": round(float(statistics.median(excess_pct[k])), 4),
                    "iqr_excess_kt_pct": round(
                        float(np.percentile(excess_pct[k], 75) - np.percentile(excess_pct[k], 25)), 4
                    ),
                    "cw_preservation_rate": round(cw_preserve[k] / max(cw_total, 1), 4),
                    "mean_gt_kendall_dist": round(float(statistics.mean(gt_kt[k])), 3),
                }
                for k in methods
            },
        }

    # Scaling runtime vs m in [5, 7, 9, 11, 13]
    m_values = [5, 7, 9, 11, 13]
    scaling_ms: Dict[str, List[float]] = {k: [] for k in methods}
    for m in m_values:
        rng = random.Random(260299 + m)
        rankings, _ = sample_mallows_profile(m, 81, 0.6, rng)
        d = pairwise_matrix(rankings, m)
        for k in methods:
            reps = 5 if (k == "kemeny" and m >= 11) else 30
            t0 = time.perf_counter()
            for _ in range(reps):
                if k == "borda":
                    borda_rank(rankings, m)
                elif k == "copeland":
                    copeland_rank(d)
                elif k == "schulze":
                    schulze_rank(d)
                else:
                    kemeny_exact_dp(d)
            dt_ms = (time.perf_counter() - t0) * 1000.0 / reps
            scaling_ms[k].append(round(dt_ms, 4))

    metrics = {
        "m_fixed": m_fixed,
        "n_voters": n_voters,
        "n_trials": n_trials,
        "regimes": regime_stats,
        "m_values": m_values,
        "scaling_ms": scaling_ms,
    }

    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # Plot 2-panel figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    rlabels = ["Mallows φ=0.2", "Mallows φ=0.5", "Mallows φ=0.8", "Condorcet Trap"]
    rkeys = [r[0] for r in regimes]
    x = np.arange(len(rkeys))
    w = 0.24
    palette = {"borda": "#d9534f", "copeland": "#f0ad4e", "schulze": "#0275d8", "kemeny": "#5cb85c"}
    for idx, k in enumerate(["borda", "copeland", "schulze"]):
        vals = [regime_stats[rk]["methods"][k]["mean_excess_kt_pct"] for rk in rkeys]
        ax1.bar(x + (idx - 1) * w, vals, width=w, color=palette[k], label=k.capitalize())
    ax1.set_xticks(x)
    ax1.set_xticklabels(rlabels, fontsize=9)
    ax1.set_ylabel("Mean excess Kendall-τ cost over Kemeny OPT (%)", fontsize=10)
    ax1.set_title("A. Optimality Gap vs Exact Kemeny (m=8, n=101, 25 trials)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=9)

    for k in methods:
        ax2.semilogy(m_values, scaling_ms[k], "o-", lw=2.1, ms=5.5, color=palette[k], label=k.capitalize())
    ax2.set_title("B. Runtime Scaling vs Candidate Count m (log scale)", fontsize=10.5, fontweight="bold")
    ax2.set_xlabel("Number of candidates m", fontsize=10)
    ax2.set_ylabel("Runtime per aggregation (ms)", fontsize=10)
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=9, loc="upper left")

    fig.suptitle("Rank Aggregation: Borda vs Copeland vs Schulze vs Exact Kemeny-Young", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["regimes"]["condorcet_trap"], indent=2))
