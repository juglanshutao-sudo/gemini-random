"""Graph Coloring Benchmark (Batch g20z P03 V2)."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from coloring_algos import (
    welsh_powell_coloring,
    smallest_last_coloring,
    dsatur_coloring,
    exact_bnb_coloring,
    _greedy_with_order,
    gen_er_graph,
    gen_crown_graph,
    gen_planar_delaunay,
    is_valid_coloring,
)


def wilson_ci95(k: int, n: int) -> tuple[float, float]:
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    n_er = 26
    seeds = 20
    algos = [("DSATUR", dsatur_coloring), ("Smallest-Last", smallest_last_coloring), ("Welsh-Powell", welsh_powell_coloring)]

    er_excess = {k: [] for k, _ in algos}
    er_opt_hits = {k: 0 for k, _ in algos}
    bnb_nodes, bnb_ms = [], []
    exact_solved = 0
    planar_colors = {k: [] for k, _ in algos}

    for s in range(seeds):
        g = gen_er_graph(n_er, 0.45, 300 + s)
        t0 = time.perf_counter()
        opt_k, opt_c, exact_ok, nodes = exact_bnb_coloring(g, return_stats=True)
        bnb_ms.append((time.perf_counter() - t0) * 1000.0)
        bnb_nodes.append(nodes)
        assert is_valid_coloring(g, opt_c)
        if exact_ok:
            exact_solved += 1
            for name, fn in algos:
                k, c = fn(g)
                assert is_valid_coloring(g, c)
                er_excess[name].append(k - opt_k)
                if k == opt_k:
                    er_opt_hits[name] += 1

        gp = gen_planar_delaunay(48, 400 + s)
        for name, fn in algos:
            k, c = fn(gp)
            assert is_valid_coloring(gp, c)
            planar_colors[name].append(k)

    # Adversarial Crown Graph (half_n=12, N=24, chi=2)
    crown = gen_crown_graph(12)
    interleaved_order = [x for i in range(12) for x in (i, 12 + i)]
    k_interleaved, _ = _greedy_with_order(crown, interleaved_order)
    crown_results = {"chi_exact": 2, "adversarial_greedy_order": k_interleaved}
    for name, fn in algos:
        kc, cc = fn(crown)
        assert is_valid_coloring(crown, cc)
        crown_results[name] = kc

    # Panel C: Runtime Scaling on ER (p=0.35) N=20..120 with IQR
    ns = [20, 40, 60, 80, 100, 120]
    scale_ms = {k: [] for k, _ in algos}
    scale_p25 = {k: [] for k, _ in algos}
    scale_p75 = {k: [] for k, _ in algos}
    for n in ns:
        gs = [gen_er_graph(n, 0.35, 500 + n + s) for s in range(7)]
        for name, fn in algos:
            ts = []
            for g in gs:
                t0 = time.perf_counter()
                fn(g)
                ts.append((time.perf_counter() - t0) * 1000.0)
            scale_ms[name].append(float(np.median(ts)))
            scale_p25[name].append(float(np.percentile(ts, 25)))
            scale_p75[name].append(float(np.percentile(ts, 75)))

    opt_rates = {k: float(er_opt_hits[k] / exact_solved) for k, _ in algos}
    opt_ci = {k: list(wilson_ci95(er_opt_hits[k], exact_solved)) for k, _ in algos}
    planar_4_count = {k: int(sum(1 for v in planar_colors[k] if v <= 4)) for k, _ in algos}
    planar_5_count = {k: int(sum(1 for v in planar_colors[k] if v == 5)) for k, _ in algos}
    planar_6p_count = {k: int(sum(1 for v in planar_colors[k] if v >= 6)) for k, _ in algos}

    metrics = {
        "n_er": n_er,
        "seeds": seeds,
        "exact_solved": exact_solved,
        "bnb_median_ms": float(np.median(bnb_ms)),
        "bnb_median_nodes": int(np.median(bnb_nodes)),
        "er_mean_excess": {k: float(np.mean(v)) for k, v in er_excess.items()},
        "er_opt_rate": opt_rates,
        "er_opt_wilson_ci95": opt_ci,
        "planar_n48_mean_colors": {k: float(np.mean(v)) for k, v in planar_colors.items()},
        "planar_n48_max_colors": {k: int(np.max(v)) for k, v in planar_colors.items()},
        "planar_n48_le4_count": planar_4_count,
        "planar_n48_eq5_count": planar_5_count,
        "planar_n48_ge6_count": planar_6p_count,
        "crown_n24_colors": crown_results,
        "scale_ns": ns,
        "scale_ms": scale_ms,
        "scale_p25": scale_p25,
        "scale_p75": scale_p75,
    }
    (out_dir / "coloring_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.0), dpi=150)
    names = [k for k, _ in algos]
    colors = ["#1f77b4", "#2ca02c", "#ff7f0e"]

    ax = axes[0]
    rates = [opt_rates[k] * 100.0 for k in names]
    lo = [max(0.0, (opt_rates[k] - opt_ci[k][0]) * 100.0) for k in names]
    hi = [max(0.0, (opt_ci[k][1] - opt_rates[k]) * 100.0) for k in names]
    bars = ax.bar(names, rates, color=colors, alpha=0.9, yerr=[lo, hi], capsize=4)
    for b, r, h_err, k in zip(bars, rates, hi, names):
        ax.text(b.get_x() + b.get_width() / 2, r + h_err + 2.5,
                f"{r:.0f}%\n(excess +{metrics['er_mean_excess'][k]:.2f})",
                ha="center", va="bottom", fontsize=8.0)
    ax.set_ylim(0, 128)
    ax.set_title(f"A. Exact χ(G) Recovery (Wilson 95% CI, n={exact_solved})", fontweight="bold")
    ax.set_ylabel("Optimal Coloring Rate (%)")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[1]
    p_means = [metrics["planar_n48_mean_colors"][k] for k in names]
    bars = ax.bar(names, p_means, color=colors, alpha=0.9)
    ax.axhline(4.0, color="#d62728", linestyle="--", linewidth=1.5, label="4-Color Theorem Bound")
    for b, v, k in zip(bars, p_means, names):
        c4, c5 = planar_4_count[k], planar_5_count[k]
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08,
                f"{v:.2f}\n(4c:{c4}/{seeds}, 5c:{c5}/{seeds})",
                ha="center", va="bottom", fontsize=8.0)
    ax.set_ylim(0, 6.4)
    ax.set_title(f"B. Planar Delaunay (N=48, n={seeds}) Colors", fontweight="bold")
    ax.set_ylabel("Mean Colors Used")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2]
    for name, c in zip(names, colors):
        ax.loglog(ns, scale_ms[name], marker="o", linewidth=2, color=c, label=name)
        ax.fill_between(ns, scale_p25[name], scale_p75[name], color=c, alpha=0.14)
    ax.set_title("C. Heuristic Runtime Scaling (Log-Log, IQR)", fontweight="bold")
    ax.set_xlabel("Vertices N (ER p=0.35)")
    ax.set_ylabel("Median Runtime (ms)")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(x) for x in ns])
    ax.legend(fontsize=8.5, loc="upper left")
    ax.grid(True, which="both", alpha=0.25)

    fig.suptitle("Graph Coloring: DSATUR vs Smallest-Last vs Welsh-Powell vs Exact BnB (Batch g20z P03 V2)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "coloring_benchmark.png", dpi=150)
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    main()
