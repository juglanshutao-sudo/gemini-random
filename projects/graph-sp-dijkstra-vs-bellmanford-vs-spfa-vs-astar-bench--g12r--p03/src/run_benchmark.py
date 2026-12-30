"""Run Shortest Path Benchmark (Dijkstra vs Bellman-Ford vs SPFA vs A*) and plot 3-panel figure."""
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from shortest_paths import dijkstra, astar, bellman_ford, spfa, make_grid_graph, make_spfa_trap_graph

OUT_DIR = Path(__file__).resolve().parent.parent / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def med_iqr(vals):
    a = np.asarray(vals, dtype=np.float64)
    return {"median": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def main():
    seeds = list(range(5))
    # Warmup
    nw, aw, cw, sw, dw = make_grid_graph(12, seed=99)
    dijkstra(nw, aw, sw, dw)
    astar(nw, aw, cw, sw, dw)
    bellman_ford(nw, aw, sw)
    spfa(nw, aw, sw)

    # Panel 1 & 2: 2D Grid Scaling (side = 10, 16, 22, 28, 34 -> N = 100..1156)
    sides = [10, 16, 22, 28, 34]
    grid_bench = []
    for side in sides:
        rec = {"side": side, "n": side * side}
        for name in ("A*", "Dijkstra", "SPFA", "BellmanFord"):
            ts, rxs = [], []
            for s in seeds:
                n, adj, coords, src, dst = make_grid_graph(side, seed=s)
                t0 = time.perf_counter()
                if name == "A*":
                    _, rx = astar(n, adj, coords, src, dst)
                elif name == "Dijkstra":
                    _, rx = dijkstra(n, adj, src, dst)
                elif name == "SPFA":
                    _, rx = spfa(n, adj, src)
                else:
                    _, rx = bellman_ford(n, adj, src)
                ts.append((time.perf_counter() - t0) * 1000.0)
                rxs.append(rx)
            rec[f"{name}_ms"] = med_iqr(ts)
            rec[f"{name}_rx"] = med_iqr(rxs)
        grid_bench.append(rec)

    # Panel 3: SPFA-Adversarial Trap Graph (k = 60, 120, 200, 320, 450)
    ks = [60, 120, 200, 320, 450]
    trap_bench = []
    for k in ks:
        rec = {"k": k, "n": 2 * k}
        for name in ("Dijkstra", "SPFA", "BellmanFord"):
            ts, rxs = [], []
            for s in seeds:
                n, adj, src, dst = make_spfa_trap_graph(k, seed=s)
                t0 = time.perf_counter()
                if name == "Dijkstra":
                    _, rx = dijkstra(n, adj, src, dst)
                elif name == "SPFA":
                    _, rx = spfa(n, adj, src)
                else:
                    _, rx = bellman_ford(n, adj, src)
                ts.append((time.perf_counter() - t0) * 1000.0)
                rxs.append(rx)
            rec[f"{name}_ms"] = med_iqr(ts)
            rec[f"{name}_rx"] = med_iqr(rxs)
        trap_bench.append(rec)

    metrics = {"grid_bench": grid_bench, "trap_bench": trap_bench}
    (OUT_DIR / "sp_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Plot 3-panel chart
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    styles = {
        "A*": ("#2ca02c", "D", "-"),
        "Dijkstra": ("#1f77b4", "s", "-"),
        "SPFA": ("#ff7f0e", "^", "--"),
        "BellmanFord": ("#d62728", "o", "-."),
    }

    ns_grid = [r["n"] for r in grid_bench]
    ax = axes[0]
    for name, (col, mk, ls) in styles.items():
        meds = [r[f"{name}_ms"]["median"] for r in grid_bench]
        p25 = [r[f"{name}_ms"]["p25"] for r in grid_bench]
        p75 = [r[f"{name}_ms"]["p75"] for r in grid_bench]
        ax.plot(ns_grid, meds, marker=mk, linestyle=ls, color=col, lw=2, label=name)
        ax.fill_between(ns_grid, p25, p75, color=col, alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns_grid)
    ax.set_xticklabels([str(x) for x in ns_grid])
    ax.set_xlabel("Grid Vertices N")
    ax.set_ylabel("Wall Time (ms, median & IQR)")
    ax.set_title("2D Geometric Grid Runtime (Source->Target)")
    ax.grid(True, alpha=0.3)

    ax = axes[1]
    for name, (col, mk, ls) in styles.items():
        meds = [r[f"{name}_rx"]["median"] for r in grid_bench]
        ax.plot(ns_grid, meds, marker=mk, linestyle=ls, color=col, lw=2, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns_grid)
    ax.set_xticklabels([str(x) for x in ns_grid])
    ax.set_xlabel("Grid Vertices N")
    ax.set_ylabel("Edge Relaxations (median, log)")
    ax.set_title("2D Grid Edge Relaxations")
    ax.grid(True, alpha=0.3)

    ax = axes[2]
    ns_trap = [r["n"] for r in trap_bench]
    for name in ("Dijkstra", "SPFA", "BellmanFord"):
        col, mk, ls = styles[name]
        meds = [r[f"{name}_ms"]["median"] for r in trap_bench]
        p25 = [r[f"{name}_ms"]["p25"] for r in trap_bench]
        p75 = [r[f"{name}_ms"]["p75"] for r in trap_bench]
        ax.plot(ns_trap, meds, marker=mk, linestyle=ls, color=col, lw=2, label=name)
        ax.fill_between(ns_trap, p25, p75, color=col, alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns_trap)
    ax.set_xticklabels([str(x) for x in ns_trap])
    ax.set_xlabel("Trap Graph Vertices N = 2k")
    ax.set_ylabel("Wall Time (ms, median & IQR)")
    ax.set_title("SPFA Adversarial Chain Trap (O(k^2) Blowup)")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), fontsize=9.5)
    fig.suptitle("Single-Source Shortest Path Benchmark: A* vs Dijkstra vs SPFA vs Bellman-Ford (5 Seeds)", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT_DIR / "sp_benchmark.png")
    plt.close(fig)
    print(
        f"P03 complete: Grid N=1156 A*={grid_bench[-1]['A*_ms']['median']:.2f}ms "
        f"Dijkstra={grid_bench[-1]['Dijkstra_ms']['median']:.2f}ms "
        f"SPFA={grid_bench[-1]['SPFA_ms']['median']:.2f}ms "
        f"BF={grid_bench[-1]['BellmanFord_ms']['median']:.2f}ms"
    )


if __name__ == "__main__":
    main()
