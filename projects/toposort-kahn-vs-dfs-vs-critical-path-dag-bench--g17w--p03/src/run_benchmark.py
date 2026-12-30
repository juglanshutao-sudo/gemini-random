"""Batch 17 P03 V2 Benchmark: DAG Topological Ordering & Decoupled PERT Scaling."""
from __future__ import annotations

import gc
import json
import math
import time
from pathlib import Path
from typing import List, Tuple
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from dag_algos import (
    dfs_toposort,
    graphlib_toposort,
    is_valid_topological_order,
    kahn_toposort,
    pert_critical_path_from_order,
)

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
T_CRIT_95_DF4 = 2.7764451051977987


def gen_dag(n: int, regime: str, seed: int) -> Tuple[List[List[int]], List[float], int]:
    rng = np.random.default_rng(seed)
    adj: List[List[int]] = [[] for _ in range(n)]
    edges = 0
    if regime == "sparse_random_dag":
        for u in range(n - 1):
            k = int(rng.integers(2, 7))  # avg out-deg ~ 4
            hi = min(n, u + max(32, n // 20))
            if hi > u + 1:
                nbrs = rng.integers(u + 1, hi, size=k)
                uniq = sorted(set(int(v) for v in nbrs))
                adj[u] = uniq
                edges += len(uniq)
    elif regime == "layered_nn_dag":
        width = max(8, int(math.sqrt(n)))
        layers = [list(range(i, min(n, i + width))) for i in range(0, n, width)]
        for l_idx in range(len(layers) - 1):
            cur, nxt = layers[l_idx], layers[l_idx + 1]
            for u in cur:
                k = min(4, len(nxt))
                chosen = sorted(int(v) for v in rng.choice(nxt, size=k, replace=False))
                adj[u] = chosen
                edges += len(chosen)
    elif regime == "deep_diamond_chain":
        for i in range(0, n - 3, 3):
            adj[i].extend([i + 1, i + 2])
            adj[i + 1].append(i + 3)
            adj[i + 2].append(i + 3)
            edges += 4
        # Connect any tail remainder nodes
        last_main = ((n - 4) // 3) * 3 + 3 if n >= 4 else 0
        for u in range(last_main, n - 1):
            adj[u].append(u + 1)
            edges += 1
    else:
        raise ValueError(regime)
    durations = [float(x) for x in rng.uniform(1.0, 10.0, size=n)]
    return adj, durations, edges


def fit_power_law(xs: List[float], ys: List[float]) -> dict:
    lx = np.log(np.array(xs, dtype=np.float64))
    ly = np.log(np.array(ys, dtype=np.float64))
    slope, intercept = np.polyfit(lx, ly, 1)
    pred = slope * lx + intercept
    ss_res = float(np.sum((ly - pred) ** 2))
    ss_tot = float(np.sum((ly - np.mean(ly)) ** 2))
    r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
    dof = max(len(xs) - 2, 1)
    se = math.sqrt((ss_res / dof) / max(float(np.sum((lx - np.mean(lx)) ** 2)), 1e-12))
    return {
        "alpha": float(slope),
        "se": float(se),
        "ci95_half": float(T_CRIT_95_DF4 * se),
        "r2": float(r2),
    }


def run_benchmark() -> None:
    ns = [500, 1000, 2000, 4000, 8000, 16000]
    seeds = list(range(1, 7))
    regimes = ["sparse_random_dag", "layered_nn_dag", "deep_diamond_chain"]
    algos = ["Kahn (Queue)", "Iterative 3-Color DFS", "PERT Passes Only", "stdlib graphlib"]

    # Warmup
    aw, dw, _ = gen_dag(500, "sparse_random_dag", 0)
    ow = kahn_toposort(500, aw)
    dfs_toposort(500, aw)
    graphlib_toposort(500, aw)
    pert_critical_path_from_order(500, aw, dw, ow)

    rng_ord = np.random.default_rng(77)
    data = {}
    for reg in regimes:
        per_a = {a: {"med": [], "p25": [], "p75": []} for a in algos}
        ve_counts = []
        for n in ns:
            buf = {a: [] for a in algos}
            es_for_n = []
            for seed in seeds:
                adj, dur, e_cnt = gen_dag(n, reg, seed)
                es_for_n.append(n + e_cnt)
                base_order = kahn_toposort(n, adj)
                assert is_valid_topological_order(n, adj, base_order)

                order_of_runs = list(algos)
                rng_ord.shuffle(order_of_runs)
                for algo in order_of_runs:
                    gc.disable()
                    t0 = time.perf_counter()
                    if algo == "Kahn (Queue)":
                        o = kahn_toposort(n, adj)
                    elif algo == "Iterative 3-Color DFS":
                        o = dfs_toposort(n, adj)
                    elif algo == "PERT Passes Only":
                        res = pert_critical_path_from_order(n, adj, dur, base_order)
                        o = res["order"]
                    else:
                        o = graphlib_toposort(n, adj)
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    gc.enable()
                    assert o is not None
                    buf[algo].append(dt_ms)
            ve_counts.append(float(np.median(es_for_n)))
            for a in algos:
                arr = np.array(buf[a])
                per_a[a]["med"].append(float(np.median(arr)))
                per_a[a]["p25"].append(float(np.percentile(arr, 25)))
                per_a[a]["p75"].append(float(np.percentile(arr, 75)))
        fits = {a: fit_power_law(ve_counts, per_a[a]["med"]) for a in algos}
        data[reg] = {"ve_median": ve_counts, "series": per_a, "power_law_vs_VE": fits}

    payload = {"ns": ns, "seeds": len(seeds), "df": len(ns) - 2, "t_crit_95": T_CRIT_95_DF4, "regimes": data}
    (RESULTS_DIR / "dag_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # V2 Chart: Shared Y-axis, X = (V + E), dashed O(V+E) reference slope, 95% t-CI & R^2
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160, sharey=True)
    colors = {
        "Kahn (Queue)": "#2563eb",
        "Iterative 3-Color DFS": "#16a34a",
        "PERT Passes Only": "#dc2626",
        "stdlib graphlib": "#7c3aed",
    }
    markers = {"Kahn (Queue)": "o", "Iterative 3-Color DFS": "s", "PERT Passes Only": "D", "stdlib graphlib": "^"}
    titles = {
        "sparse_random_dag": "A. Sparse Random DAG (avg out-deg~4)",
        "layered_nn_dag": "B. Layered NN Compute DAG",
        "deep_diamond_chain": "C. Deep Diamond-Chain DAG",
    }

    for ax, reg in zip(axes, regimes):
        ve = np.array(data[reg]["ve_median"])
        for a in algos:
            med = data[reg]["series"][a]["med"]
            p25 = data[reg]["series"][a]["p25"]
            p75 = data[reg]["series"][a]["p75"]
            f = data[reg]["power_law_vs_VE"][a]
            ax.loglog(
                ve, med, marker=markers[a], color=colors[a], linewidth=1.9,
                label=f"{a}: a={f['alpha']:.2f}+/-{f['ci95_half']:.2f} (R2={f['r2']:.3f})"
            )
            ax.fill_between(ve, p25, p75, color=colors[a], alpha=0.14)
        # Reference O(V+E) slope line anchored to Kahn's first point
        ref_y = data[reg]["series"]["Kahn (Queue)"]["med"][0] * (ve / ve[0])
        ax.loglog(ve, ref_y, "--", color="#6b7280", linewidth=1.2, label="O(V+E) reference (a=1.00)")
        ax.set_xlabel("Graph Work Size V + E (log)")
        ax.set_title(titles[reg])
        ax.grid(True, which="both", alpha=0.22)
        ax.legend(fontsize=7.2, loc="upper left", framealpha=0.92)

    axes[0].set_ylabel("Single-Thread Runtime (ms, log, Shared Y)")
    fig.suptitle(
        "Batch 17 P03 V2 — DAG Toposort vs Decoupled PERT vs stdlib graphlib (6 seeds, 95% t-CI, df=4)",
        fontsize=11.5, fontweight="bold", y=0.98
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "dag_benchmark.png", dpi=160)
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
