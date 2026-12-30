"""Single-threaded V2 Benchmark for APSP (adds general shuffled negative graph & SciPy csgraph)."""
from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path
from scipy.stats import t as student_t

from apsp_algos import floyd_warshall, johnson_apsp, repeated_dijkstra


def gen_graph(kind: str, n: int, seed: int):
    rng = random.Random(seed)
    seen = set()
    edges = []
    if kind == "sparse_pos":
        for u in range(n):
            while sum(1 for a, _ in seen if a == u) < 3:
                v = rng.randrange(n)
                if v != u and (u, v) not in seen:
                    seen.add((u, v))
                    edges.append((u, v, rng.uniform(1.0, 20.0)))
    elif kind == "dense_pos":
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.45:
                    edges.append((u, v, rng.uniform(1.0, 20.0)))
    elif kind == "sparse_neg_general":
        # General cyclic graph with negative edges but guaranteed non-negative cycles via node potentials
        pot = [rng.uniform(-10.0, 10.0) for _ in range(n)]
        for u in range(n):
            cnt = 0
            while cnt < 4:
                v = rng.randrange(n)
                if v != u and (u, v) not in seen:
                    seen.add((u, v))
                    w = pot[v] - pot[u] + rng.uniform(0.5, 10.0)
                    edges.append((u, v, w))
                    cnt += 1
        rng.shuffle(edges)  # Defeat topological-order Bellman-Ford shortcut
    return edges


def to_csr(n: int, edges):
    if not edges:
        return csr_matrix((n, n), dtype=np.float64)
    rows = [u for u, _, _ in edges]
    cols = [v for _, v, _ in edges]
    vals = [w for _, _, w in edges]
    return csr_matrix((vals, (rows, cols)), shape=(n, n), dtype=np.float64)


def fit_power_law(ns, meds):
    lx = np.log(np.array(ns, dtype=np.float64))
    ly = np.log(np.array(meds, dtype=np.float64))
    slope, intercept = np.polyfit(lx, ly, 1)
    pred = slope * lx + intercept
    ss_res = float(np.sum((ly - pred) ** 2))
    ss_tot = float(np.sum((ly - np.mean(ly)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    df = len(ns) - 2
    se = float(np.sqrt(ss_res / max(df, 1) / np.sum((lx - np.mean(lx)) ** 2)))
    ci95 = float(student_t.ppf(0.975, df=max(df, 1)) * se)
    return round(float(slope), 3), round(ci95, 3), round(r2, 4)


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns = [20, 40, 60, 90, 120]
    seeds = 5
    regimes = ["sparse_pos", "dense_pos", "sparse_neg_general"]
    data = {}

    for reg in regimes:
        algs = ["Floyd-Warshall", "Johnson", "SciPy csgraph (J)"] + (["Repeated Dijkstra"] if reg != "sparse_neg_general" else [])
        series = {a: {"med": [], "p25": [], "p75": []} for a in algs}
        for n in ns:
            per = {a: [] for a in algs}
            for s in range(seeds):
                edges = gen_graph(reg, n, 200 + s * 31 + n)
                csr = to_csr(n, edges)
                for a, fn in [
                    ("Floyd-Warshall", lambda: floyd_warshall(n, edges)),
                    ("Johnson", lambda: johnson_apsp(n, edges)),
                    ("Repeated Dijkstra", lambda: repeated_dijkstra(n, edges)),
                    ("SciPy csgraph (J)", lambda: shortest_path(csr, method="J", directed=True)),
                ]:
                    if a not in per:
                        continue
                    t0 = time.perf_counter()
                    fn()
                    per[a].append((time.perf_counter() - t0) * 1000.0)
            for a in algs:
                series[a]["med"].append(float(np.median(per[a])))
                series[a]["p25"].append(float(np.percentile(per[a], 25)))
                series[a]["p75"].append(float(np.percentile(per[a], 75)))
        pl = {a: dict(zip(["slope", "ci95", "r2"], fit_power_law(ns, series[a]["med"]))) for a in algs}
        data[reg] = {"series": series, "power_law": pl}

    (out_dir / "apsp_metrics.json").write_text(json.dumps({"ns": ns, "seeds": seeds, "regimes": data}, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.0), dpi=150, sharey=True)
    titles = {
        "sparse_pos": "A. Sparse Positive Graph (E = 3V)",
        "dense_pos": "B. Dense Positive Graph (p = 0.45)",
        "sparse_neg_general": "C. General Negative-Edge Graph (Shuffled)",
    }
    colors = {"Floyd-Warshall": "#d62728", "Johnson": "#1f77b4", "Repeated Dijkstra": "#2ca02c", "SciPy csgraph (J)": "#9467bd"}
    markers = {"Floyd-Warshall": "s", "Johnson": "o", "Repeated Dijkstra": "^", "SciPy csgraph (J)": "D"}

    for ax, reg in zip(axes, regimes):
        for a, vals in data[reg]["series"].items():
            pl = data[reg]["power_law"][a]
            ax.loglog(ns, vals["med"], color=colors[a], marker=markers[a], linewidth=1.8,
                      label=f"{a}: α={pl['slope']:.2f}±{pl['ci95']:.2f} (R²={pl['r2']:.3f})")
            ax.fill_between(ns, vals["p25"], vals["p75"], color=colors[a], alpha=0.14)
        ax.set_xticks(ns)
        ax.xaxis.set_major_locator(FixedLocator(ns))
        ax.xaxis.set_major_formatter(FixedFormatter([str(v) for v in ns]))
        ax.set_title(titles[reg])
        ax.set_xlabel("Vertices V (log)")
        if reg == "sparse_neg_general":
            ax.text(0.03, 0.05, "Repeated Dijkstra omitted\n(requires w ≥ 0)", transform=ax.transAxes, fontsize=7.5, color="#374151", bbox=dict(boxstyle="round,pad=0.25", fc="#f3f4f6", ec="#d1d5db"))
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=7.3, loc="upper left")
    axes[0].set_ylabel("Single-Thread Runtime (ms, log)")
    fig.suptitle("Batch 18 P03 V2 — APSP Scaling vs SciPy csgraph (bands=IQR across 5 seeds; α CI df=3 sizes)", fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "apsp_benchmark.png")
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    main()
