"""Graph Coloring Benchmark (Batch g20z P03)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from coloring_algos import welsh_powell_coloring, smallest_last_coloring, dsatur_coloring, exact_bnb_coloring, gen_er_graph, gen_planar_delaunay, is_valid_coloring


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Panel A: Optimality & Chromatic Excess vs Exact BnB on N=26 ER (p=0.45) and Planar (N=36)
    n_er = 26
    seeds = 12
    algos = [("DSATUR", dsatur_coloring), ("Smallest-Last", smallest_last_coloring), ("Welsh-Powell", welsh_powell_coloring)]

    er_excess = {k: [] for k, _ in algos}
    er_opt_rate = {k: 0 for k, _ in algos}
    planar_colors = {k: [] for k, _ in algos}

    for s in range(seeds):
        g = gen_er_graph(n_er, 0.45, 300 + s)
        opt_k, opt_c, exact_ok = exact_bnb_coloring(g)
        assert exact_ok and is_valid_coloring(g, opt_c)
        for name, fn in algos:
            k, c = fn(g)
            assert is_valid_coloring(g, c)
            er_excess[name].append(k - opt_k)
            if k == opt_k:
                er_opt_rate[name] += 1

        gp = gen_planar_delaunay(48, 400 + s)
        for name, fn in algos:
            k, c = fn(gp)
            assert is_valid_coloring(gp, c)
            planar_colors[name].append(k)

    # Panel C: Runtime Scaling on ER (p=0.35) N=20..120
    ns = [20, 40, 60, 80, 100, 120]
    scale_ms = {k: [] for k, _ in algos}
    for n in ns:
        gs = [gen_er_graph(n, 0.35, 500 + n + s) for s in range(5)]
        for name, fn in algos:
            ts = []
            for g in gs:
                t0 = time.perf_counter()
                fn(g)
                ts.append((time.perf_counter() - t0) * 1000.0)
            scale_ms[name].append(float(np.median(ts)))

    metrics = {
        "n_er": n_er,
        "seeds": seeds,
        "er_mean_excess": {k: float(np.mean(v)) for k, v in er_excess.items()},
        "er_opt_rate": {k: float(v / seeds) for k, v in er_opt_rate.items()},
        "planar_n48_mean_colors": {k: float(np.mean(v)) for k, v in planar_colors.items()},
        "planar_n48_max_colors": {k: int(np.max(v)) for k, v in planar_colors.items()},
        "scale_ns": ns,
        "scale_ms": scale_ms,
    }
    (out_dir / "coloring_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    names = [k for k, _ in algos]
    colors = ["#1f77b4", "#2ca02c", "#ff7f0e"]

    ax = axes[0]
    rates = [metrics["er_opt_rate"][k] * 100.0 for k in names]
    bars = ax.bar(names, rates, color=colors, alpha=0.9)
    for b, r, k in zip(bars, rates, names):
        ax.text(b.get_x() + b.get_width() / 2, r + 2.0, f"{r:.0f}%\n(+{metrics['er_mean_excess'][k]:.2f})", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylim(0, 118)
    ax.set_title("A. Exact χ(G) Recovery (ER N=26, p=0.45)", fontweight="bold")
    ax.set_ylabel("Optimal Coloring Rate (%)")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[1]
    p_means = [metrics["planar_n48_mean_colors"][k] for k in names]
    bars = ax.bar(names, p_means, color=colors, alpha=0.9)
    ax.axhline(4.0, color="#d62728", linestyle="--", linewidth=1.5, label="4-Color Theorem Bound")
    for b, v, k in zip(bars, p_means, names):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.2f}\n(max {metrics['planar_n48_max_colors'][k]})", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylim(0, 6.2)
    ax.set_title("B. Planar Delaunay (N=48) Colors Used", fontweight="bold")
    ax.set_ylabel("Mean Colors Used")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2]
    for name, c in zip(names, colors):
        ax.plot(ns, scale_ms[name], marker="o", linewidth=2, color=c, label=name)
    ax.set_title("C. Heuristic Runtime Scaling (ER p=0.35)", fontweight="bold")
    ax.set_xlabel("Vertices N")
    ax.set_ylabel("Median Runtime (ms)")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.grid(True, alpha=0.25)

    fig.suptitle("Graph Coloring: DSATUR vs Smallest-Last vs Welsh-Powell vs Exact BnB (Batch g20z P03)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "coloring_benchmark.png", dpi=150)
    plt.close(fig)
    print("P03 V1 benchmark complete.")


if __name__ == "__main__":
    main()
