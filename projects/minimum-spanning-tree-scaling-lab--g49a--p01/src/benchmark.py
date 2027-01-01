"""Benchmark 4 MST algorithms across sparse, medium-dense, and near-complete regimes."""
import csv
import json
import os
import random
import statistics
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mst_algos import kruskal_mst, prim_heap_mst, prim_dense_mst, boruvka_mst

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gen_graph(n: int, regime: str, seed: int):
    rng = random.Random(seed)
    edges = {}
    # Spanning backbone for connectivity
    order = list(range(n))
    rng.shuffle(order)
    for i in range(1, n):
        u, v = order[i - 1], order[i]
        a, b = (u, v) if u < v else (v, u)
        edges[(a, b)] = round(rng.uniform(1.0, 100.0), 4)
    if regime == "sparse":
        target = min(3 * n, n * (n - 1) // 2)
        while len(edges) < target:
            u = rng.randrange(n)
            v = rng.randrange(n)
            if u == v:
                continue
            a, b = (u, v) if u < v else (v, u)
            if (a, b) not in edges:
                edges[(a, b)] = round(rng.uniform(1.0, 100.0), 4)
    else:
        p = 0.35 if regime == "medium_dense" else 0.80
        for u in range(n):
            for v in range(u + 1, n):
                if (u, v) not in edges and rng.random() < p:
                    edges[(u, v)] = round(rng.uniform(1.0, 100.0), 4)
    return [(u, v, w) for (u, v), w in edges.items()]


def measure(fn, n, edges, repeats=2):
    fn(n, edges)  # warmup
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(n, edges)
        best = min(best, (time.perf_counter() - t0) * 1000.0)
    return best


def main():
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    regimes = [
        ("sparse", "Sparse Random (E = 3V)"),
        ("medium_dense", "Medium-Dense (p = 0.35)"),
        ("near_complete", "Near-Complete (p = 0.80)"),
    ]
    sizes = [40, 80, 140, 220, 320]
    algos = [
        ("Kruskal (DSU)", kruskal_mst, "#1f77b4", "o"),
        ("Prim (Binary Heap)", prim_heap_mst, "#2ca02c", "D"),
        ("Prim (Dense O(V^2))", prim_dense_mst, "#d62728", "s"),
        ("Boruvka", boruvka_mst, "#ff7f0e", "^"),
    ]
    rows = []
    for rkey, _rtitle in regimes:
        for n in sizes:
            instances = [gen_graph(n, rkey, 4901 + k * 97 + n) for k in range(5)]
            # Verify all 4 algorithms produce identical MST weight on instance 0
            w0 = kruskal_mst(n, instances[0])[0]
            for _aname, afn, _, _ in algos[1:]:
                wa = afn(n, instances[0])[0]
                assert abs(w0 - wa) < 1e-6, f"MST mismatch: {w0} vs {wa}"
            for aname, afn, _, _ in algos:
                ts = [measure(afn, n, inst) for inst in instances]
                qs = statistics.quantiles(ts, n=4, method="inclusive")
                rows.append({
                    "regime": rkey,
                    "n": n,
                    "algorithm": aname,
                    "p25_ms": round(qs[0], 4),
                    "median_ms": round(qs[1], 4),
                    "p75_ms": round(qs[2], 4),
                })

    csv_path = os.path.join(ROOT, "data", "benchmark_results.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "p25_ms", "median_ms", "p75_ms"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(ROOT, "data", "benchmark_summary.json"), "w") as f:
        json.dump(rows, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    for ax, (rkey, rtitle) in zip(axes, regimes):
        for aname, _, color, marker in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == aname]
            xs = [r["n"] for r in sub]
            ys = [r["median_ms"] for r in sub]
            yerr_lo = [max(0.0, r["median_ms"] - r["p25_ms"]) for r in sub]
            yerr_hi = [max(0.0, r["p75_ms"] - r["median_ms"]) for r in sub]
            ax.errorbar(xs, ys, yerr=[yerr_lo, yerr_hi], label=aname, color=color,
                        marker=marker, linewidth=2, capsize=3)
        ax.set_title(rtitle, fontweight="bold")
        ax.set_xlabel("Vertices |V|")
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.grid(True, which="both", linestyle="--", alpha=0.3)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, IQR [p25, p75])")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), frameon=True)
    fig.suptitle("Minimum Spanning Tree Scaling: 5-Instance Median & True IQR", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(os.path.join(ROOT, "assets", "benchmark.png"), dpi=160)
    print(f"P01 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    main()
