"""V2 Benchmark for P03: MST Algorithms (Kruskal vs PrimHeap vs PrimDense vs Boruvka).

Remediates all Wave-2 findings:
- Warmup + shuffled algorithm execution order per seed
- Reports BOTH native-representation time AND end-to-end time from canonical edge list
- Fits empirical OLS log-log scaling slopes alpha (T ~ V^alpha) and R^2 in mst_metrics.json & legend
- Asserts exact weight AND edge-count (used == n-1) agreement
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mst_algos import (
    kruskal_mst, prim_heap_mst, prim_dense_mst, boruvka_mst,
    edges_to_adj, edges_to_matrix, make_sparse_graph, make_dense_graph
)

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
RES.mkdir(parents=True, exist_ok=True)


def fit_log_log(xs, ys):
    lx = np.log(np.asarray(xs, dtype=np.float64))
    ly = np.log(np.asarray(ys, dtype=np.float64))
    slope, intercept = np.polyfit(lx, ly, 1)
    pred = slope * lx + intercept
    ss_res = float(np.sum((ly - pred) ** 2))
    ss_tot = float(np.sum((ly - np.mean(ly)) ** 2))
    r2 = 1.0 - ss_res / max(ss_tot, 1e-15)
    return round(float(slope), 3), round(float(r2), 4)


def main():
    # Untimed warmup
    ew, aw = make_sparse_graph(100, avg_deg=8, seed=99)
    kruskal_mst(100, ew); prim_heap_mst(100, aw); boruvka_mst(100, ew)
    ed, ad, md = make_dense_graph(50, seed=99)
    prim_dense_mst(50, md)

    seeds = list(range(6))
    sparse_ns = [200, 500, 1000, 2000]
    dense_ns = [60, 120, 220, 340]
    rng = random.Random(13)

    sparse_res = []
    for n in sparse_ns:
        rec = {"n": n, "avg_deg": 8, "edges": [], "Kruskal": [], "PrimHeap": [], "Boruvka": [], "PrimHeap_e2e": []}
        for s in seeds:
            edges, adj = make_sparse_graph(n, avg_deg=8, seed=s)
            rec["edges"].append(len(edges))
            order = ["Kruskal", "PrimHeap", "Boruvka", "PrimHeap_e2e"]
            rng.shuffle(order)
            out = {}
            for alg in order:
                t0 = time.perf_counter()
                if alg == "Kruskal":
                    out[alg] = kruskal_mst(n, edges)
                elif alg == "PrimHeap":
                    out[alg] = prim_heap_mst(n, adj)
                elif alg == "PrimHeap_e2e":
                    out[alg] = prim_heap_mst(n, edges_to_adj(n, edges))
                else:
                    out[alg] = boruvka_mst(n, edges)
                rec[alg].append((time.perf_counter() - t0) * 1000.0)
            wk, uk = out["Kruskal"]
            for alg in ("PrimHeap", "Boruvka", "PrimHeap_e2e"):
                assert abs(wk - out[alg][0]) < 1e-6 and uk == out[alg][1] == n - 1
        row = {"n": n, "E": int(np.median(rec["edges"]))}
        for alg in ("Kruskal", "PrimHeap", "Boruvka", "PrimHeap_e2e"):
            row[alg] = {
                "median_ms": round(float(np.median(rec[alg])), 3),
                "p25": round(float(np.percentile(rec[alg], 25)), 3),
                "p75": round(float(np.percentile(rec[alg], 75)), 3),
            }
        sparse_res.append(row)

    dense_res = []
    for n in dense_ns:
        rec = {"Kruskal": [], "PrimHeap": [], "PrimDense": [], "PrimDense_e2e": [], "Boruvka": []}
        for s in seeds:
            edges, adj, mat = make_dense_graph(n, seed=s)
            order = ["Kruskal", "PrimHeap", "PrimDense", "PrimDense_e2e", "Boruvka"]
            rng.shuffle(order)
            out = {}
            for alg in order:
                t0 = time.perf_counter()
                if alg == "Kruskal":
                    out[alg] = kruskal_mst(n, edges)
                elif alg == "PrimHeap":
                    out[alg] = prim_heap_mst(n, adj)
                elif alg == "PrimDense":
                    out[alg] = prim_dense_mst(n, mat)
                elif alg == "PrimDense_e2e":
                    out[alg] = prim_dense_mst(n, edges_to_matrix(n, edges))
                else:
                    out[alg] = boruvka_mst(n, edges)
                rec[alg].append((time.perf_counter() - t0) * 1000.0)
            wk, uk = out["Kruskal"]
            for alg in ("PrimHeap", "PrimDense", "PrimDense_e2e", "Boruvka"):
                assert abs(wk - out[alg][0]) < 1e-6 and uk == out[alg][1] == n - 1
        row = {"n": n, "E": n * (n - 1) // 2}
        for alg in ("Kruskal", "PrimHeap", "PrimDense", "PrimDense_e2e", "Boruvka"):
            row[alg] = {
                "median_ms": round(float(np.median(rec[alg])), 3),
                "p25": round(float(np.percentile(rec[alg], 25)), 3),
                "p75": round(float(np.percentile(rec[alg], 75)), 3),
            }
        dense_res.append(row)

    slopes = {
        "sparse": {a: dict(zip(("alpha", "r2"), fit_log_log(sparse_ns, [r[a]["median_ms"] for r in sparse_res]))) for a in ("Kruskal", "PrimHeap", "Boruvka")},
        "dense": {a: dict(zip(("alpha", "r2"), fit_log_log(dense_ns, [r[a]["median_ms"] for r in dense_res]))) for a in ("Kruskal", "PrimHeap", "PrimDense", "Boruvka")},
    }
    payload = {
        "metadata": {"seeds": seeds, "sparse_avg_deg": 8, "weight_dist": "Uniform(0.1, 100.0)", "shuffled_order": True},
        "log_log_slopes": slopes,
        "sparse": sparse_res,
        "dense": dense_res,
    }
    (RES / "mst_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Visual chart (V2: log-log slope alpha in legend, explicit ticks, mathtext)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.2), dpi=160)
    cols = {"Kruskal": "#1f77b4", "PrimHeap": "#ff7f0e", "PrimDense": "#d62728", "Boruvka": "#2ca02c"}

    ax = axes[0]
    for alg in ("Kruskal", "PrimHeap", "Boruvka"):
        med = [r[alg]["median_ms"] for r in sparse_res]
        p25 = [r[alg]["p25"] for r in sparse_res]
        p75 = [r[alg]["p75"] for r in sparse_res]
        a_sl = slopes["sparse"][alg]["alpha"]
        ax.plot(sparse_ns, med, marker="o", lw=2.2, label=f"{alg} ($\\alpha={a_sl:.2f}$)", color=cols[alg])
        ax.fill_between(sparse_ns, p25, p75, color=cols[alg], alpha=0.14)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xticks(sparse_ns); ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("Vertices $V$ (Sparse Simple Graph, Avg Deg = 8)")
    ax.set_ylabel("Runtime (ms, log, Median & IQR)")
    ax.set_title("Sparse Graph MST Scaling (6 Seeds)", fontweight="bold")
    ax.legend(frameon=False)
    ax.grid(True, which="both", alpha=0.22)

    ax = axes[1]
    for alg in ("Kruskal", "PrimHeap", "PrimDense", "Boruvka"):
        med = [r[alg]["median_ms"] for r in dense_res]
        p25 = [r[alg]["p25"] for r in dense_res]
        p75 = [r[alg]["p75"] for r in dense_res]
        a_sl = slopes["dense"][alg]["alpha"]
        ax.plot(dense_ns, med, marker="s", lw=2.2, label=f"{alg} ($\\alpha={a_sl:.2f}$)", color=cols[alg])
        ax.fill_between(dense_ns, p25, p75, color=cols[alg], alpha=0.14)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xticks(dense_ns); ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter()); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel(r"Vertices $V$ (Complete Graph $E = V(V-1)/2$)")
    ax.set_ylabel("Runtime (ms, log, Median & IQR)")
    ax.set_title(r"Dense Graph MST: $O(V^2)$ PrimDense Beats $O(E \log V)$", fontweight="bold")
    ax.legend(frameon=False)
    ax.grid(True, which="both", alpha=0.22)

    fig.suptitle("Batch 13 P03: Minimum Spanning Tree Algorithms (Kruskal vs Prim vs Boruvka)", fontsize=13, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RES / "mst_benchmark.png", dpi=160)
    plt.close(fig)
    d_last = dense_res[-1]
    print(f"P03 V2 done: Dense N=340 PrimDense={d_last['PrimDense']['median_ms']:.2f}ms (e2e={d_last['PrimDense_e2e']['median_ms']:.2f}ms) vs Kruskal={d_last['Kruskal']['median_ms']:.2f}ms vs Boruvka={d_last['Boruvka']['median_ms']:.2f}ms")


if __name__ == "__main__":
    main()
