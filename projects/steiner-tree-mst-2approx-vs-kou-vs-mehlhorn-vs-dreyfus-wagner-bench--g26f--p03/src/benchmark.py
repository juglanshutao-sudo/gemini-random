"""V2 Benchmark: Steiner Tree on Random Geometric + Non-Euclidean Erdos-Renyi graphs with IQR/p95 bands."""
from __future__ import annotations
import json
import pathlib
import random
import statistics
import time
from typing import Dict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .methods import (
    generate_random_geometric_graph,
    generate_random_weighted_er_graph,
    steiner_dreyfus_wagner,
    steiner_kmb,
    steiner_mehlhorn,
    steiner_takahashi_matsuyama,
    verify_steiner_tree,
)


def run_benchmark(out_dir: pathlib.Path) -> Dict:
    n_nodes = 35
    k_values = [4, 6, 8, 10]
    n_trials = 25
    algos = ["dreyfus_wagner", "kmb", "mehlhorn", "takahashi_matsuyama"]

    families = {
        "random_geometric": lambda s: generate_random_geometric_graph(n_nodes, radius=0.34, seed=s),
        "erdos_renyi_non_metric": lambda s: generate_random_weighted_er_graph(n_nodes, p=0.22, seed=s),
    }

    results: Dict[str, Dict] = {}
    for fam, gen in families.items():
        by_k: Dict[str, Dict] = {}
        for k in k_values:
            ratios = {a: [] for a in algos}
            times_ms = {a: [] for a in algos}
            for seed in range(n_trials):
                adj = gen(260300 + k * 100 + seed + (0 if fam == "random_geometric" else 50000))
                rng = random.Random(260350 + k * 100 + seed)
                terminals = rng.sample(range(n_nodes), k)

                t0 = time.perf_counter()
                opt = steiner_dreyfus_wagner(adj, terminals)
                times_ms["dreyfus_wagner"].append((time.perf_counter() - t0) * 1000.0)
                ratios["dreyfus_wagner"].append(1.0)

                for name, fn in [
                    ("kmb", steiner_kmb),
                    ("mehlhorn", steiner_mehlhorn),
                    ("takahashi_matsuyama", steiner_takahashi_matsuyama),
                ]:
                    t0 = time.perf_counter()
                    w, edges = fn(adj, terminals)
                    dt = (time.perf_counter() - t0) * 1000.0
                    assert verify_steiner_tree(n_nodes, edges, terminals), f"{name} invalid tree"
                    ratios[name].append(w / max(opt, 1e-12))
                    times_ms[name].append(dt)

            by_k[str(k)] = {
                a: {
                    "mean_ratio": round(float(statistics.mean(ratios[a])), 5),
                    "p95_ratio": round(float(np.percentile(ratios[a], 95)), 5),
                    "max_ratio": round(float(max(ratios[a])), 5),
                    "median_ms": round(float(statistics.median(times_ms[a])), 4),
                    "iqr_ms": round(float(np.percentile(times_ms[a], 75) - np.percentile(times_ms[a], 25)), 4),
                }
                for a in algos
            }
        results[fam] = by_k

    metrics = {"n_nodes": n_nodes, "k_values": k_values, "n_trials": n_trials, "families": results}
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # 2-panel figure: Panel A = Non-Euclidean ER mean + p95 markers (no occlusion!), Panel B = Runtime + IQR
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    palette = {
        "dreyfus_wagner": "#2c3e50",
        "kmb": "#0275d8",
        "mehlhorn": "#16a085",
        "takahashi_matsuyama": "#e67e22",
    }
    styles = {
        "kmb": ("o-", 2.4, 6.5, "KMB (mean, p95 △)"),
        "mehlhorn": ("s--", 2.0, 5.5, "Mehlhorn (mean, p95 ▽)"),
        "takahashi_matsuyama": ("D:", 2.0, 5.5, "Takahashi-Matsuyama (mean)"),
    }
    er = results["erdos_renyi_non_metric"]
    offsets = {"kmb": -0.1, "mehlhorn": 0.1, "takahashi_matsuyama": 0.0}
    for a in ["kmb", "mehlhorn", "takahashi_matsuyama"]:
        fmt, lw, ms, lbl = styles[a]
        xs = [k + offsets[a] for k in k_values]
        means = [er[str(k)][a]["mean_ratio"] for k in k_values]
        p95s = [er[str(k)][a]["p95_ratio"] for k in k_values]
        ax1.plot(xs, means, fmt, lw=lw, ms=ms, color=palette[a], label=lbl)
        if a in ("kmb", "mehlhorn"):
            mk = "^" if a == "kmb" else "v"
            ax1.scatter(xs, p95s, marker=mk, s=36, color=palette[a], alpha=0.65)
    ax1.axhline(1.0, color="#2c3e50", ls="--", lw=1.2, label="Dreyfus-Wagner Exact OPT = 1.0")
    ax1.set_title(f"A. Non-Euclidean ER Approx. Ratio (n={n_nodes}, {n_trials} trials; △/▽=p95)", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Number of terminals |S|", fontsize=9.5)
    ax1.set_ylabel("Weight / OPT (lower is better)", fontsize=9.5)
    ax1.set_xticks(k_values)
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=8.2, loc="upper right")

    labels_b = {
        "dreyfus_wagner": "Dreyfus-Wagner (Exact)",
        "kmb": "KMB (Metric Closure)",
        "mehlhorn": "Mehlhorn (Voronoi)",
        "takahashi_matsuyama": "Takahashi-Matsuyama",
    }
    for a in algos:
        meds = [er[str(k)][a]["median_ms"] for k in k_values]
        iqrs = [er[str(k)][a]["iqr_ms"] for k in k_values]
        ax2.errorbar(k_values, meds, yerr=iqrs, fmt="o-", lw=2.0, ms=5.5, capsize=3, color=palette[a], label=labels_b[a])
    ax2.set_yscale("log")
    ax2.set_title(f"B. Median Runtime vs |S| (log scale, ±IQR, {n_trials} trials)", fontsize=10, fontweight="bold")
    ax2.set_xlabel("Number of terminals |S|", fontsize=9.5)
    ax2.set_ylabel("Median runtime (ms)", fontsize=9.5)
    ax2.set_xticks(k_values)
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8.2, loc="upper left")

    fig.suptitle("Graph Steiner Tree: Exact Dreyfus-Wagner vs KMB vs Mehlhorn vs Greedy", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["families"]["erdos_renyi_non_metric"]["8"], indent=2))
