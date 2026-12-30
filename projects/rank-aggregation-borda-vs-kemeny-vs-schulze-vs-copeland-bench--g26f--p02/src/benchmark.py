"""V2 Benchmark: Borda vs Copeland vs Schulze vs Exact Kemeny-Young (fair end-to-end timing + cyclic regimes)."""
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
        ("mallows_phi_0.5", 0.5),
        ("mallows_phi_0.85", 0.85),
        ("impartial_culture", 1.0),
        ("condorcet_trap", None),
    ]
    m_fixed = 8
    n_voters = 101
    n_trials = 30
    methods = ["borda", "copeland", "schulze", "kemeny"]

    regime_stats: Dict[str, Dict] = {}
    for rname, phi in regimes:
        excess_pct = {k: [] for k in methods}
        cw_preserve = {k: 0 for k in methods}
        cw_total = 0

        for seed in range(n_trials):
            rng = random.Random(260200 + seed * 19)
            if phi is not None:
                # Random ground-truth permutation prevents ascending-index tie-break bias
                pi0 = list(range(m_fixed))
                rng.shuffle(pi0)
                rankings, _ = sample_mallows_profile(m_fixed, n_voters, phi, rng, ground_truth=pi0)
            else:
                rankings = build_condorcet_trap_profile(m_fixed, n_voters, rng)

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
                }
                for k in methods
            },
        }

    # Fair end-to-end scaling runtime from raw rankings (including pairwise_matrix for pairwise methods!)
    m_values = [5, 7, 9, 11, 13]
    scaling_median_ms: Dict[str, List[float]] = {k: [] for k in methods}
    scaling_iqr_ms: Dict[str, List[float]] = {k: [] for k in methods}
    for m in m_values:
        rng = random.Random(260299 + m)
        rankings, _ = sample_mallows_profile(m, 81, 0.85, rng)
        for k in methods:
            reps = 7 if (k == "kemeny" and m >= 11) else 15
            samples = []
            for _ in range(reps):
                t0 = time.perf_counter()
                if k == "borda":
                    borda_rank(rankings, m)
                elif k == "copeland":
                    copeland_rank(pairwise_matrix(rankings, m))
                elif k == "schulze":
                    schulze_rank(pairwise_matrix(rankings, m))
                else:
                    kemeny_exact_dp(pairwise_matrix(rankings, m))
                samples.append((time.perf_counter() - t0) * 1000.0)
            q1, q3 = float(np.percentile(samples, 25)), float(np.percentile(samples, 75))
            scaling_median_ms[k].append(round(float(statistics.median(samples)), 4))
            scaling_iqr_ms[k].append(round(q3 - q1, 4))

    metrics = {
        "m_fixed": m_fixed,
        "n_voters": n_voters,
        "n_trials": n_trials,
        "timing_scope": "end_to_end_including_pairwise_matrix",
        "regimes": regime_stats,
        "m_values": m_values,
        "scaling_median_ms": scaling_median_ms,
        "scaling_iqr_ms": scaling_iqr_ms,
    }

    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # Plot 2-panel figure with IQR error bars + zero annotations + explicit Kemeny=0% note
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    rlabels = ["Mallows φ=0.5", "Mallows φ=0.85", "Impartial (φ=1.0)", "Condorcet Trap"]
    rkeys = [r[0] for r in regimes]
    x = np.arange(len(rkeys))
    w = 0.25
    palette = {"borda": "#d9534f", "copeland": "#f0ad4e", "schulze": "#0275d8", "kemeny": "#2ca02c"}
    for idx, k in enumerate(["borda", "copeland", "schulze"]):
        means = [regime_stats[rk]["methods"][k]["mean_excess_kt_pct"] for rk in rkeys]
        iqrs = [regime_stats[rk]["methods"][k]["iqr_excess_kt_pct"] for rk in rkeys]
        bars = ax1.bar(x + (idx - 1) * w, means, width=w, yerr=iqrs, capsize=3, color=palette[k], label=k.capitalize())
        for b, val in zip(bars, means):
            if val < 0.005:
                ax1.text(b.get_x() + b.get_width() / 2, 0.02, "0", ha="center", va="bottom", fontsize=7.5, color="#555555")
    ax1.set_xticks(x)
    ax1.set_xticklabels(rlabels, fontsize=8.8)
    ax1.set_ylabel("Mean excess Kendall-τ cost over Kemeny OPT (%)\n(error bars = IQR; Kemeny = 0% baseline)", fontsize=9)
    ax1.set_title(f"A. Optimality Gap vs Exact Kemeny (m={m_fixed}, n={n_voters}, {n_trials} trials)", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=8.5, loc="upper left")

    for k in methods:
        ax2.errorbar(
            m_values, scaling_median_ms[k], yerr=scaling_iqr_ms[k],
            fmt="o-", lw=2.1, ms=5.5, capsize=3, color=palette[k], label=k.capitalize(),
        )
    ax2.set_yscale("log")
    ax2.set_xticks(m_values)
    ax2.set_title("B. End-to-End Median Runtime vs m (n=81, incl. pairwise build)", fontsize=10.2, fontweight="bold")
    ax2.set_xlabel("Number of candidates m", fontsize=9.5)
    ax2.set_ylabel("Median end-to-end runtime (ms, ±IQR)", fontsize=9.5)
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Rank Aggregation: Borda vs Copeland vs Schulze vs Exact Kemeny-Young", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["regimes"]["impartial_culture"], indent=2))
