"""Benchmark for DAG Toposort (Kahn vs Iterative DFS) & PERT Critical Path across 3 Topologies."""
from __future__ import annotations
import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from dag_algos import kahn_toposort, dfs_toposort, pert_critical_path, is_valid_topological_order


def gen_dag(regime: str, n: int, seed: int):
    rng = random.Random(seed)
    perm = list(range(n))
    rng.shuffle(perm)
    adj = [[] for _ in range(n)]
    if regime == "sparse_random_dag":
        for i in range(n - 1):
            u = perm[i]
            k = min(4, n - 1 - i)
            targets = rng.sample(range(i + 1, n), k)
            for j in targets:
                adj[u].append(perm[j])
    elif regime == "layered_nn_dag":
        layers = max(4, int(n ** 0.5))
        per_l = max(1, n // layers)
        for i in range(n):
            li = i // per_l
            nxt_s = (li + 1) * per_l
            nxt_e = min(n, (li + 2) * per_l)
            if nxt_s < nxt_e:
                u = perm[i]
                k = min(4, nxt_e - nxt_s)
                for j in rng.sample(range(nxt_s, nxt_e), k):
                    adj[u].append(perm[j])
    elif regime == "deep_diamond_chain":
        # Chain of 4-node diamonds: u -> (a, b) -> v
        for i in range(0, n - 3, 3):
            u, a, b, v = perm[i], perm[i + 1], perm[i + 2], perm[i + 3]
            adj[u].extend([a, b])
            adj[a].append(v)
            adj[b].append(v)
    else:
        raise ValueError(regime)
    durations = [rng.uniform(1.0, 10.0) for _ in range(n)]
    return adj, durations


def fit_power_law(ns, ys):
    lx = np.log(np.array(ns, dtype=np.float64))
    ly = np.log(np.maximum(1e-9, np.array(ys, dtype=np.float64)))
    slope, intercept = np.polyfit(lx, ly, 1)
    resid = ly - (slope * lx + intercept)
    ss_tot = float(np.sum((ly - np.mean(ly)) ** 2)) + 1e-12
    r2 = 1.0 - float(np.sum(resid ** 2)) / ss_tot
    se = float(np.sqrt(np.sum(resid ** 2) / max(1, len(ns) - 2) / np.sum((lx - lx.mean()) ** 2)))
    return float(slope), se, r2


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns = [500, 1000, 2000, 4000, 8000, 16000]
    seeds = [11, 22, 33, 44, 55, 66]
    regimes = ["sparse_random_dag", "layered_nn_dag", "deep_diamond_chain"]
    algos = ["Kahn (Queue)", "Iterative 3-Color DFS", "PERT Critical Path"]

    metrics = {"metadata": {"ns": ns, "seeds": seeds, "df": len(ns) - 2}, "regimes": {}, "scaling": {}}

    for reg in regimes:
        metrics["regimes"][reg] = {a: [] for a in algos}
        for n in ns:
            buckets = {a: [] for a in algos}
            for s in seeds:
                adj, dur = gen_dag(reg, n, s)
                t0 = time.perf_counter()
                o_k = kahn_toposort(n, adj)
                buckets["Kahn (Queue)"].append((time.perf_counter() - t0) * 1000.0)
                t0 = time.perf_counter()
                o_d = dfs_toposort(n, adj)
                buckets["Iterative 3-Color DFS"].append((time.perf_counter() - t0) * 1000.0)
                t0 = time.perf_counter()
                cp = pert_critical_path(n, adj, dur)
                buckets["PERT Critical Path"].append((time.perf_counter() - t0) * 1000.0)
                assert o_k is not None and is_valid_topological_order(n, adj, o_k)
                assert o_d is not None and is_valid_topological_order(n, adj, o_d)
                assert cp is not None and cp["makespan"] > 0.0
            for a in algos:
                vals = buckets[a]
                metrics["regimes"][reg][a].append({
                    "n": n, "median_ms": round(float(np.median(vals)), 4),
                    "p25_ms": round(float(np.percentile(vals, 25)), 4),
                    "p75_ms": round(float(np.percentile(vals, 75)), 4),
                })
        metrics["scaling"][reg] = {}
        for a in algos:
            rows = metrics["regimes"][reg][a]
            slope, se, r2 = fit_power_law([r["n"] for r in rows], [r["median_ms"] for r in rows])
            metrics["scaling"][reg][a] = {"alpha": round(slope, 4), "se": round(se, 4), "r2": round(r2, 4)}

    (out_dir / "dag_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(1, 3, figsize=(15.4, 5.0), dpi=160)
    colors = {"Kahn (Queue)": "#059669", "Iterative 3-Color DFS": "#2563eb", "PERT Critical Path": "#d97706"}
    markers = {"Kahn (Queue)": "o", "Iterative 3-Color DFS": "s", "PERT Critical Path": "^"}
    titles = [
        ("sparse_random_dag", "A. Sparse Random DAG (avg deg≈4)"),
        ("layered_nn_dag", "B. Layered Neural-Net DAG"),
        ("deep_diamond_chain", "C. Deep Diamond-Chain DAG"),
    ]
    for ax, (reg, title) in zip(axes, titles):
        for a in algos:
            rows = metrics["regimes"][reg][a]
            xs = [r["n"] for r in rows]
            med = [r["median_ms"] for r in rows]
            p25 = [r["p25_ms"] for r in rows]
            p75 = [r["p75_ms"] for r in rows]
            sc = metrics["scaling"][reg][a]
            lbl = f"{a} (α={sc['alpha']:.2f}±{sc['se']:.2f} SE)"
            ax.plot(xs, med, marker=markers[a], color=colors[a], lw=1.9, label=lbl)
            ax.fill_between(xs, p25, p75, color=colors[a], alpha=0.15)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_title(title)
        ax.set_xlabel("Vertices V")
        ax.set_ylabel("Pure Solve Runtime (ms, log, IQR)")
        ax.legend(fontsize=7.3, loc="upper left")

    fig.suptitle("DAG Topological Ordering & PERT Critical Path Scaling (V=500..16000, 6 seeds, df=4)", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "dag_benchmark.png")
    plt.close(fig)
    print("P03 benchmark complete.")


if __name__ == "__main__":
    main()
