"""V1 Benchmark for P03: Kruskal vs Heap-Prim vs Dense-Prim vs Boruvka."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

from mst_algos import kruskal_mst, prim_heap_mst, prim_dense_mst, boruvka_mst, make_sparse_graph, make_dense_graph

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def _iqr(v):
    a = np.asarray(v, dtype=float)
    return {"median": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def main() -> None:
    seeds = list(range(6))
    sparse_ns = [200, 500, 1000, 2000, 3500]
    sparse_rows = []
    for n in sparse_ns:
        ms = {k: [] for k in ("Kruskal", "PrimHeap", "Boruvka")}
        for s in seeds:
            edges, adj = make_sparse_graph(n, avg_deg=8, seed=s)
            t0 = time.perf_counter(); wk, _ = kruskal_mst(n, edges); ms["Kruskal"].append((time.perf_counter() - t0) * 1000)
            t0 = time.perf_counter(); wp, _ = prim_heap_mst(n, adj); ms["PrimHeap"].append((time.perf_counter() - t0) * 1000)
            t0 = time.perf_counter(); wb, _ = boruvka_mst(n, edges); ms["Boruvka"].append((time.perf_counter() - t0) * 1000)
            assert abs(wk - wp) < 1e-8 and abs(wk - wb) < 1e-8
        sparse_rows.append({"N": n, **{k: _iqr(ms[k]) for k in ms}})

    dense_ns = [60, 100, 160, 240, 340]
    dense_rows = []
    for n in dense_ns:
        ms = {k: [] for k in ("Kruskal", "PrimHeap", "PrimDense", "Boruvka")}
        for s in seeds:
            edges, adj, mat = make_dense_graph(n, seed=s)
            t0 = time.perf_counter(); wk, _ = kruskal_mst(n, edges); ms["Kruskal"].append((time.perf_counter() - t0) * 1000)
            t0 = time.perf_counter(); wp, _ = prim_heap_mst(n, adj); ms["PrimHeap"].append((time.perf_counter() - t0) * 1000)
            t0 = time.perf_counter(); wd, _ = prim_dense_mst(n, mat); ms["PrimDense"].append((time.perf_counter() - t0) * 1000)
            t0 = time.perf_counter(); wb, _ = boruvka_mst(n, edges); ms["Boruvka"].append((time.perf_counter() - t0) * 1000)
            assert abs(wk - wp) < 1e-8 and abs(wk - wd) < 1e-8 and abs(wk - wb) < 1e-8
        dense_rows.append({"N": n, "E": n * (n - 1) // 2, **{k: _iqr(ms[k]) for k in ms}})

    payload = {"metadata": {"n_seeds": len(seeds), "seeds": seeds}, "sparse": sparse_rows, "dense": dense_rows}
    (RESULTS_DIR / "mst_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), dpi=160)
    cols = {"Kruskal": "#1f77b4", "PrimHeap": "#ff7f0e", "PrimDense": "#2ca02c", "Boruvka": "#d62728"}

    ax = axes[0]
    ns = [r["N"] for r in sparse_rows]
    for k in ("Kruskal", "PrimHeap", "Boruvka"):
        med = [r[k]["median"] for r in sparse_rows]
        p25, p75 = [r[k]["p25"] for r in sparse_rows], [r[k]["p75"] for r in sparse_rows]
        ax.plot(ns, med, marker="o", lw=2.2, color=cols[k], label=k)
        ax.fill_between(ns, p25, p75, color=cols[k], alpha=0.14)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.xaxis.set_minor_formatter(NullFormatter()); ax.set_xticks(ns); ax.set_xticklabels([str(x) for x in ns])
    ax.set_xlabel("Vertices V (Sparse avg_deg=8)")
    ax.set_ylabel("Runtime (ms, log)")
    ax.set_title("Sparse Graph MST Scaling (E = 4V)")
    ax.grid(True, alpha=0.25); ax.legend(fontsize=9, loc="upper left")

    ax = axes[1]
    dns = [r["N"] for r in dense_rows]
    for k in ("PrimDense", "PrimHeap", "Kruskal", "Boruvka"):
        med = [r[k]["median"] for r in dense_rows]
        p25, p75 = [r[k]["p25"] for r in dense_rows], [r[k]["p75"] for r in dense_rows]
        ax.plot(dns, med, marker="s", lw=2.2, color=cols[k], label=k)
        ax.fill_between(dns, p25, p75, color=cols[k], alpha=0.14)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.xaxis.set_minor_formatter(NullFormatter()); ax.set_xticks(dns); ax.set_xticklabels([str(x) for x in dns])
    ax.set_xlabel("Vertices V (Dense Complete Graph, E = V(V-1)/2)")
    ax.set_ylabel("Runtime (ms, log)")
    ax.set_title("Dense Graph MST: O(V^2) PrimDense Beats O(E log V)")
    ax.grid(True, alpha=0.25); ax.legend(fontsize=9, loc="upper left")

    fig.suptitle("Minimum Spanning Tree Benchmark: Kruskal vs Prim (Heap/Dense) vs Boruvka (6 Seeds)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(RESULTS_DIR / "mst_benchmark.png")
    plt.close(fig)
    dlast = dense_rows[-1]
    print(f"P03 V1 done: Dense N=340 PrimDense={dlast['PrimDense']['median']:.2f}ms vs Kruskal={dlast['Kruskal']['median']:.2f}ms vs PrimHeap={dlast['PrimHeap']['median']:.2f}ms")


if __name__ == "__main__":
    main()
