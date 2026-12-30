"""Euclidean TSP Benchmark (Batch g21a P01 V1)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from tsp_algos import gen_tsp_coords, dist_matrix, held_karp_exact, mst_2approx, tsp_2opt, tsp_or_opt, tsp_simulated_annealing


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Panel A: Exact gap vs Held-Karp at N=14 (uniform & clustered, 8 seeds each)
    n_exact = 14
    seeds = 8
    algos = [
        ("MST 2-Approx", lambda D, s: mst_2approx(D)),
        ("2-opt", lambda D, s: tsp_2opt(D)),
        ("Or-opt (3-opt)", lambda D, s: tsp_or_opt(D)),
        ("Simulated Annealing", lambda D, s: tsp_simulated_annealing(D, seed=s, steps=2500)),
    ]
    gaps = {"uniform": {k: [] for k, _ in algos}, "clustered": {k: [] for k, _ in algos}}
    hk_ms = []
    for reg, cl in [("uniform", False), ("clustered", True)]:
        for s in range(seeds):
            D = dist_matrix(gen_tsp_coords(n_exact, 100 + s + (50 if cl else 0), clustered=cl))
            t0 = time.perf_counter()
            opt_len, _ = held_karp_exact(D)
            if not cl:
                hk_ms.append((time.perf_counter() - t0) * 1000.0)
            for name, fn in algos:
                ln, _ = fn(D, s)
                gaps[reg][name].append((ln - opt_len) / opt_len * 100.0)

    # Panel C: Runtime Scaling N=15..60
    ns = [15, 25, 35, 45, 60]
    scale_ms = {k: [] for k, _ in algos}
    scale_len = {k: [] for k, _ in algos}
    for n in ns:
        Ds = [dist_matrix(gen_tsp_coords(n, 300 + n + s, clustered=False)) for s in range(5)]
        for name, fn in algos:
            ts, ls = [], []
            for s, D in enumerate(Ds):
                t0 = time.perf_counter()
                ln, _ = fn(D, s)
                ts.append((time.perf_counter() - t0) * 1000.0)
                ls.append(ln)
            scale_ms[name].append(float(np.median(ts)))
            scale_len[name].append(float(np.median(ls)))

    metrics = {
        "n_exact": n_exact,
        "seeds": seeds,
        "held_karp_n14_ms_med": float(np.median(hk_ms)),
        "gap_pct_med": {r: {k: float(np.median(v)) for k, v in d.items()} for r, d in gaps.items()},
        "gap_pct_p75": {r: {k: float(np.percentile(v, 75)) for k, v in d.items()} for r, d in gaps.items()},
        "scale_ns": ns,
        "scale_ms": scale_ms,
        "scale_len_n60": {k: scale_len[k][-1] for k, _ in algos},
    }
    (out_dir / "tsp_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.9), dpi=150)
    names = [k for k, _ in algos]
    colors = ["#7f7f7f", "#1f77b4", "#2ca02c", "#ff7f0e"]

    x = np.arange(len(names))
    w = 0.36
    ax = axes[0]
    u_vals = [metrics["gap_pct_med"]["uniform"][k] for k in names]
    c_vals = [metrics["gap_pct_med"]["clustered"][k] for k in names]
    ax.bar(x - w / 2, u_vals, width=w, color="#1f77b4", label="Uniform")
    ax.bar(x + w / 2, c_vals, width=w, color="#ff7f0e", label="Clustered")
    ax.set_xticks(x)
    ax.set_xticklabels(["MST-2x", "2-opt", "Or-opt", "SA"], fontsize=8.5)
    ax.set_title(f"A. Optimality Gap vs Held-Karp (N={n_exact})", fontweight="bold")
    ax.set_ylabel("Median Gap over Exact OPT (%)")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[1]
    for name, c in zip(names, colors):
        ax.plot(ns, scale_len[name], marker="o", linewidth=2, color=c, label=name)
    ax.set_title("B. Tour Length Scaling (Uniform)", fontweight="bold")
    ax.set_xlabel("Cities N")
    ax.set_ylabel("Median Tour Length")
    ax.grid(True, alpha=0.25)

    ax = axes[2]
    for name, c in zip(names, colors):
        ax.semilogy(ns, scale_ms[name], marker="s", linewidth=2, color=c, label=name)
    ax.set_title("C. Single-Thread Runtime Scaling", fontweight="bold")
    ax.set_xlabel("Cities N")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=8.5, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Euclidean TSP: Held-Karp vs MST-2Approx vs 2-opt vs Or-opt vs SA (Batch g21a P01)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(out_dir / "tsp_benchmark.png", dpi=150)
    plt.close(fig)
    print("P01 V1 benchmark complete.")


if __name__ == "__main__":
    main()
