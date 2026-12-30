"""V2 Benchmark for P03: Dijkstra vs A* (Manhattan) vs Bellman-Ford vs SPFA."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

from shortest_paths import (
    dijkstra,
    astar,
    bellman_ford,
    spfa,
    make_grid_graph,
    make_spfa_trap_graph,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def _iqr(vals: list[float]) -> dict:
    a = np.asarray(vals, dtype=np.float64)
    return {
        "median": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
    }


def main() -> None:
    seeds = list(range(8))
    sides = [16, 24, 32, 42, 50]
    grid_rows = []
    for side in sides:
        n_nodes = side * side
        ms = {k: [] for k in ("A*", "Dijkstra", "SPFA", "BellmanFord")}
        rx = {k: [] for k in ("A*", "Dijkstra", "SPFA", "BellmanFord")}
        n_edges = 0
        for s in seeds:
            n, adj, coords = make_grid_graph(side, seed=s)
            n_edges = sum(len(a) for a in adj)
            src = (side // 2) * side + 1
            dst = (side // 2) * side + (side - 2)

            t0 = time.perf_counter()
            d_as, r_as = astar(n, adj, coords, src, dst, metric="manhattan")
            ms["A*"].append((time.perf_counter() - t0) * 1000.0)
            rx["A*"].append(r_as)

            t0 = time.perf_counter()
            d_dj, r_dj = dijkstra(n, adj, src, dst)
            ms["Dijkstra"].append((time.perf_counter() - t0) * 1000.0)
            rx["Dijkstra"].append(r_dj)

            t0 = time.perf_counter()
            d_sp, r_sp = spfa(n, adj, src)
            ms["SPFA"].append((time.perf_counter() - t0) * 1000.0)
            rx["SPFA"].append(r_sp)

            t0 = time.perf_counter()
            d_bf, r_bf = bellman_ford(n, adj, src)
            ms["BellmanFord"].append((time.perf_counter() - t0) * 1000.0)
            rx["BellmanFord"].append(r_bf)

            assert abs(d_as - d_dj[dst]) < 1e-9
            assert abs(d_sp[dst] - d_dj[dst]) < 1e-9
            assert abs(d_bf[dst] - d_dj[dst]) < 1e-9

        grid_rows.append({
            "side": side,
            "N": n_nodes,
            "E": n_edges,
            **{f"{k}_ms": _iqr(ms[k]) for k in ms},
            **{f"{k}_rx": _iqr(rx[k]) for k in rx},
        })

    # Panel 3: True O(k^2) SPFA Adversarial Trap (N = 2k)
    trap_ks = [40, 80, 140, 220, 320]
    trap_rows = []
    for k in trap_ks:
        n, adj = make_spfa_trap_graph(k)
        n_edges = sum(len(a) for a in adj)
        ms = {alg: [] for alg in ("Dijkstra", "SPFA", "BellmanFord")}
        rx = {}
        for _ in range(5):
            t0 = time.perf_counter()
            d_dj, r_dj = dijkstra(n, adj, 0)
            ms["Dijkstra"].append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            d_sp, r_sp = spfa(n, adj, 0)
            ms["SPFA"].append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            d_bf, r_bf = bellman_ford(n, adj, 0)
            ms["BellmanFord"].append((time.perf_counter() - t0) * 1000.0)

            assert abs(d_dj[-1] - d_sp[-1]) < 1e-9
            assert abs(d_dj[-1] - d_bf[-1]) < 1e-9
            rx = {"Dijkstra": r_dj, "SPFA": r_sp, "BellmanFord": r_bf}

        trap_rows.append({
            "k": k,
            "N": n,
            "E": n_edges,
            **{f"{alg}_ms": _iqr(ms[alg]) for alg in ms},
            **{f"{alg}_rx": rx[alg] for alg in rx},
        })

    # Assert true quadratic SPFA blowup (relaxations / k strictly increases)
    ratios = [r["SPFA_rx"] / r["k"] for r in trap_rows]
    assert ratios[-1] > ratios[0] * 4.0, f"SPFA trap did not blow up quadratically: {ratios}"

    payload = {
        "metadata": {
            "n_seeds": len(seeds),
            "seeds": seeds,
            "grid_weight_range": [1.0, 1.35],
            "astar_heuristic": "Manhattan (admissible, scale=1.0)",
            "note": "A* and Dijkstra use dst early-exit on Panels 1-2; SPFA and Bellman-Ford compute full SSSP.",
        },
        "grid_scaling": grid_rows,
        "spfa_trap": trap_rows,
    }
    (RESULTS_DIR / "sp_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 1x3 figure with clean tick formatting (zero minor-tick collisions!)
    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.9), dpi=160)
    cols = {"A*": "#2ca02c", "Dijkstra": "#1f77b4", "SPFA": "#ff7f0e", "BellmanFord": "#d62728"}
    ns = [r["N"] for r in grid_rows]

    # Panel 1: 2D Grid Runtime
    ax = axes[0]
    for alg in ("A*", "Dijkstra", "SPFA", "BellmanFord"):
        med = [r[f"{alg}_ms"]["median"] for r in grid_rows]
        p25 = [r[f"{alg}_ms"]["p25"] for r in grid_rows]
        p75 = [r[f"{alg}_ms"]["p75"] for r in grid_rows]
        ax.plot(ns, med, marker="o", lw=2.2, color=cols[alg], label=alg)
        ax.fill_between(ns, p25, p75, color=cols[alg], alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xticks(ns)
    ax.set_xticklabels([str(x) for x in ns])
    ax.set_xlabel("2D Grid Vertices N")
    ax.set_ylabel("Runtime (ms, log)")
    ax.set_title("2D Grid Point-to-Point vs SSSP Runtime")
    ax.grid(True, which="major", alpha=0.28)
    ax.legend(fontsize=8.5, loc="upper left")

    # Panel 2: Edge Relaxations
    ax = axes[1]
    for alg in ("A*", "Dijkstra", "SPFA", "BellmanFord"):
        med = [r[f"{alg}_rx"]["median"] for r in grid_rows]
        p25 = [r[f"{alg}_rx"]["p25"] for r in grid_rows]
        p75 = [r[f"{alg}_rx"]["p75"] for r in grid_rows]
        ax.plot(ns, med, marker="s", lw=2.2, color=cols[alg], label=alg)
        ax.fill_between(ns, p25, p75, color=cols[alg], alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xticks(ns)
    ax.set_xticklabels([str(x) for x in ns])
    ax.set_xlabel("2D Grid Vertices N")
    ax.set_ylabel("Edge Relaxations (log)")
    ax.set_title("Manhattan A* Prunes Relaxations vs Dijkstra")
    ax.grid(True, which="major", alpha=0.28)
    ax.legend(fontsize=8.5, loc="upper left")

    # Panel 3: True O(k^2) SPFA Trap (Relaxations & Runtime — clean non-colliding ticks!)
    ax = axes[2]
    tns = [r["N"] for r in trap_rows]
    for alg in ("Dijkstra", "SPFA", "BellmanFord"):
        med = [r[f"{alg}_ms"]["median"] for r in trap_rows]
        p25 = [r[f"{alg}_ms"]["p25"] for r in trap_rows]
        p75 = [r[f"{alg}_ms"]["p75"] for r in trap_rows]
        ax.plot(tns, med, marker="^", lw=2.2, color=cols[alg], label=alg)
        ax.fill_between(tns, p25, p75, color=cols[alg], alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xticks(tns)
    ax.set_xticklabels([str(x) for x in tns])
    ax.set_xlabel("Trap Graph Vertices N = 2k (no coords -> A* N/A)")
    ax.set_ylabel("Runtime (ms, log)")
    ax.set_title("Adversarial SPFA Trap: True $O(k^2)$ Blowup")
    ax.grid(True, which="major", alpha=0.28)
    ax.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Single-Source Shortest Paths Benchmark (8 Seeds, Median ± IQR)", fontsize=13.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(RESULTS_DIR / "sp_benchmark.png")
    plt.close(fig)
    print(
        f"P03 V2 done: Grid N=2500 A*={grid_rows[-1]['A*_ms']['median']:.2f}ms ({int(grid_rows[-1]['A*_rx']['median'])} rx) "
        f"vs Dijkstra={grid_rows[-1]['Dijkstra_ms']['median']:.2f}ms ({int(grid_rows[-1]['Dijkstra_rx']['median'])} rx) | "
        f"Trap N=640 SPFA={trap_rows[-1]['SPFA_ms']['median']:.2f}ms ({trap_rows[-1]['SPFA_rx']} rx) vs Dijkstra={trap_rows[-1]['Dijkstra_ms']['median']:.2f}ms ({trap_rows[-1]['Dijkstra_rx']} rx)"
    )


if __name__ == "__main__":
    main()
