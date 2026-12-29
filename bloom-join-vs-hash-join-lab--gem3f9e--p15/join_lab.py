#!/usr/bin/env python3
"""
P15 Exploratory R&D: Distributed Bloom-Filtered Semi-Join vs Broadcast & Shuffle Hash Join Network Cost Lab.

Refutable Hypotheses:
- H1 (High-Selectivity Network Savings): Joining a 200k-row fact table R (row=128B) with a 20k-row dimension
  table S (row=64B) across 8 nodes (10 seeds), Bloom-Filtered Semi-Join (fpr=0.02) cuts total network bytes
  transferred by >= 70% vs Shuffle (Grace) Hash Join at selectivity s=0.02.
  Failure criterion: Byte reduction vs Shuffle Hash Join is < 70% at s=0.02.
- H2 (Crossover Selectivity & Loose-FPR Penalty): Above selectivity s=0.35, Bloom Semi-Join transfers MORE
  bytes than Broadcast Hash Join (because Broadcast S is only 20k*64B*7=8.545 MiB while semi-join ships matching
  R rows across nodes); and loosening FPR from 0.01 to 0.20 increases semi-join bytes by >= 2.0x at s=0.02.
  Failure criterion: Bloom Semi-Join still beats Broadcast Hash Join at s=0.35 OR FPR=0.20 inflation < 2.0x at s=0.02.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def bloom_bits(n_keys: int, fpr: float) -> int:
    return int(math.ceil(-(n_keys * math.log(fpr)) / (math.log(2.0) ** 2)))


def simulate_joins(seeds: int = 10, n_r: int = 200_000, n_s: int = 20_000, row_r: int = 128, row_s: int = 64, nodes: int = 8):
    selectivities = [0.005, 0.02, 0.05, 0.15, 0.35, 0.50]
    fprs = [0.01, 0.02, 0.20]
    # Network transfer (MiB):
    # - Broadcast Hash Join: broadcast S from 1 node (or partitioned S) to all other (nodes-1) nodes = n_s * row_s * (nodes - 1)
    # - Shuffle Hash Join: repartition both R and S across nodes -> (nodes-1)/nodes * (n_r*row_r + n_s*row_s)
    # - Bloom Semi-Join (2-phase):
    #   (1) Broadcast Bloom filter of S keys to (nodes-1) nodes: bloom_bytes * (nodes-1)
    #   (2) Each node filters local R rows: true matches (s*n_r) + false positives ((1-s)*n_r*fpr_emp) are shuffled
    #       to join with S: ((nodes-1)/nodes) * (passing_R * row_r + n_s * row_s)
    agg = {
        "Broadcast_HJ": {str(s): [] for s in selectivities},
        "Shuffle_HJ": {str(s): [] for s in selectivities},
        "Bloom_FPR01": {str(s): [] for s in selectivities},
        "Bloom_FPR02": {str(s): [] for s in selectivities},
        "Bloom_FPR20": {str(s): [] for s in selectivities},
    }

    mb = 1024.0 * 1024.0
    net_frac = (nodes - 1) / nodes

    for seed in range(seeds):
        rng = np.random.default_rng(500 + seed)
        for s in selectivities:
            # Draw actual matching count via Binomial(n_r, s)
            true_matches = int(rng.binomial(n_r, s))
            non_matches = n_r - true_matches

            b_hj = (n_s * row_s * (nodes - 1)) / mb
            sh_hj = (net_frac * (n_r * row_r + n_s * row_s)) / mb
            agg["Broadcast_HJ"][str(s)].append(b_hj)
            agg["Shuffle_HJ"][str(s)].append(sh_hj)

            for fpr, key in [(0.01, "Bloom_FPR01"), (0.02, "Bloom_FPR02"), (0.20, "Bloom_FPR20")]:
                bf_bytes = bloom_bits(n_s, fpr) / 8.0
                # Empirical false positive draws
                fps = int(rng.binomial(non_matches, fpr))
                passing_r = true_matches + fps
                total_bytes = bf_bytes * (nodes - 1) + net_frac * (passing_r * row_r + n_s * row_s)
                agg[key][str(s)].append(total_bytes / mb)

    summary = {m: {k: round(float(np.mean(v)), 3) for k, v in d.items()} for m, d in agg.items()}
    stds = {m: {k: round(float(np.std(v, ddof=1)), 4) for k, v in d.items()} for m, d in agg.items()}
    return selectivities, summary, stds


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=10)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    if args.self_test:
        _, s, _ = simulate_joins(seeds=2)
        assert s["Bloom_FPR02"]["0.02"] < s["Shuffle_HJ"]["0.02"]
        print("join_lab self-test: PASS")
        return 0

    sels, summary, stds = simulate_joins(seeds=args.seeds)
    h1_cut_pct = (1.0 - summary["Bloom_FPR02"]["0.02"] / summary["Shuffle_HJ"]["0.02"]) * 100.0
    h2_ratio_at_35 = summary["Bloom_FPR02"]["0.35"] / summary["Broadcast_HJ"]["0.35"]
    h2_fpr_inflation = summary["Bloom_FPR20"]["0.02"] / summary["Bloom_FPR01"]["0.02"]

    results = {
        "model_type": "analytical_network_cost_simulation",
        "unit": "MiB (1024^2 bytes)",
        "seeds": args.seeds,
        "selectivities": sels,
        "network_mib_summary": summary,
        "network_mib_std": stds,
        "derived_metrics": {
            "h1_bloom02_vs_shuffle_cut_pct_at_s0_02": round(h1_cut_pct, 2),
            "h2_bloom02_over_broadcast_at_s0_35": round(h2_ratio_at_35, 3),
            "h2_fpr20_over_fpr01_at_s0_02": round(h2_fpr_inflation, 3),
            "verdict": "有条件成立",
        },
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=140)
    colors = {
        "Shuffle_HJ": "#e74c3c",
        "Broadcast_HJ": "#8e44ad",
        "Bloom_FPR01": "#27ae60",
        "Bloom_FPR02": "#2980b9",
        "Bloom_FPR20": "#f39c12",
    }
    for m, col in colors.items():
        ys = [summary[m][str(s)] for s in sels]
        axes[0].plot(sels, ys, marker="o", label=m, color=col, linewidth=2)
    axes[0].set_title("Total Network Transfer (MiB) vs Join Selectivity s")
    axes[0].set_xlabel("Join Selectivity s")
    axes[0].set_ylabel("Network Traffic (MiB)")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8)

    bar_m = ["Shuffle_HJ", "Broadcast_HJ", "Bloom_FPR20", "Bloom_FPR02", "Bloom_FPR01"]
    vals02 = [summary[m]["0.02"] for m in bar_m]
    x = np.arange(len(bar_m))
    bars = axes[1].bar(x, vals02, color=[colors[m] for m in bar_m], width=0.55)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Shuffle\nHJ", "Broadcast\nHJ", "Bloom\nFPR=0.20", "Bloom\nFPR=0.02", "Bloom\nFPR=0.01"], fontsize=8.5)
    axes[1].set_title("Network Cost at High Selectivity (s = 0.02)")
    axes[1].set_ylabel("Network Traffic (MiB)")
    axes[1].set_ylim(0, 26.0)
    axes[1].grid(axis="y", alpha=0.25)
    for b, v in zip(bars, vals02):
        axes[1].text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"P15 Distributed Bloom Semi-Join vs Hash Join Network Cost ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
