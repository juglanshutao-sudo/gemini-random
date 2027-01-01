"""V2 empirical scaling benchmark for 4 SCC algorithms across 3 graph regimes (clean ticks, true O(V(V+E)) separation)."""

import csv
import json
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from src.scc_algos import tarjan_scc, kosaraju_scc, gabow_scc, naive_bfs_scc

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"


def gen_sparse_digraph(n: int, seed: int) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    edges = set()
    target = 3 * n
    while len(edges) < target:
        u = rng.randrange(n)
        v = rng.randrange(n)
        if u != v:
            edges.add((u, v))
    return list(edges)


def gen_multi_ring_dag(n: int, seed: int) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    ring_sz = max(4, int(n ** 0.5))
    perm = list(range(n))
    rng.shuffle(perm)
    edges = []
    blocks = [perm[i:i + ring_sz] for i in range(0, n, ring_sz)]
    for blk in blocks:
        for i in range(len(blk)):
            edges.append((blk[i], blk[(i + 1) % len(blk)]))
    for bi in range(len(blocks) - 1):
        for _ in range(3):
            u = rng.choice(blocks[bi])
            bj = rng.randrange(bi + 1, len(blocks))
            v = rng.choice(blocks[bj])
            edges.append((u, v))
    return edges


def gen_layered_dag_small_sccs(n: int, seed: int) -> list[tuple[int, int]]:
    """Dense forward-layered DAG of 3-node cycles (scc_count ~ V/3) exposing Naive BFS O(V(V+E)) blowup."""
    rng = random.Random(seed)
    perm = list(range(n))
    rng.shuffle(perm)
    blocks = [perm[i:i + 3] for i in range(0, n, 3)]
    edges = []
    for blk in blocks:
        for i in range(len(blk)):
            edges.append((blk[i], blk[(i + 1) % len(blk)]))
    # Forward cross-edges across layers so forward BFS traverses O(V) nodes per small SCC
    nb = len(blocks)
    for bi in range(nb - 1):
        for u in blocks[bi]:
            for _ in range(3):
                bj = rng.randrange(bi + 1, min(nb, bi + 25))
                v = rng.choice(blocks[bj])
                edges.append((u, v))
    return edges


def quartiles(vals: list[float]) -> tuple[float, float, float]:
    s = sorted(vals)
    q = statistics.quantiles(s, n=4)
    return q[0], statistics.median(s), q[2]


def run_benchmark() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    regimes = [
        ("sparse_3v", "Sparse Digraph (E = 3V)", gen_sparse_digraph, [100, 250, 500, 1000, 2000]),
        ("multi_ring_dag", "Multi-Ring Condensation DAG", gen_multi_ring_dag, [100, 250, 500, 1000, 2000]),
        ("layered_small_sccs", "Layered DAG of 3-Cycles (many SCCs)", gen_layered_dag_small_sccs, [100, 250, 500, 1000, 2000]),
    ]
    algos = [
        ("tarjan", "Tarjan (Iterative)", tarjan_scc, None),
        ("kosaraju", "Kosaraju (2-Pass)", kosaraju_scc, None),
        ("gabow", "Gabow (Path-Based)", gabow_scc, None),
        ("naive_bfs", "Naive BFS (<=500)", naive_bfs_scc, 500),
    ]

    rows = []
    summary: dict = {}
    repeats = 5

    for reg_key, reg_label, gen_fn, sizes in regimes:
        summary[reg_key] = {}
        for n in sizes:
            instances = [gen_fn(n, 5000 + i * 97 + n) for i in range(5)]
            refs = [tarjan_scc(n, inst) for inst in instances]
            scc_med = int(statistics.median(len(r) for r in refs))
            for algo_key, algo_label, fn, cap in algos:
                if cap is not None and n > cap:
                    continue
                for inst, ref in zip(instances, refs):
                    assert fn(n, inst) == ref, f"Mismatch {algo_key} on {reg_key} n={n}"
                samples_ms = []
                for inst in instances:
                    best_t = None
                    for _ in range(repeats):
                        t0 = time.perf_counter()
                        fn(n, inst)
                        dt = (time.perf_counter() - t0) * 1000.0
                        if best_t is None or dt < best_t:
                            best_t = dt
                    samples_ms.append(best_t)
                p25, med, p75 = quartiles(samples_ms)
                rows.append({
                    "regime": reg_key,
                    "n": n,
                    "algorithm": algo_key,
                    "median_ms": round(med, 4),
                    "p25_ms": round(p25, 4),
                    "p75_ms": round(p75, 4),
                    "scc_count_med": scc_med,
                })
                summary[reg_key].setdefault(algo_key, []).append({
                    "n": n, "median_ms": round(med, 4), "p25_ms": round(p25, 4), "p75_ms": round(p75, 4), "scc_count_med": scc_med
                })

    csv_path = DATA_DIR / "benchmark_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "algorithm", "median_ms", "p25_ms", "p75_ms", "scc_count_med"])
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    styles = {
        "tarjan": ("#1f77b4", "-", "o", "Tarjan (Iterative)"),
        "kosaraju": ("#d62728", "--", "s", "Kosaraju (2-Pass)"),
        "gabow": ("#2ca02c", "-.", "^", "Gabow (Path-Based)"),
        "naive_bfs": ("#ff7f0e", ":", "D", "Naive BFS (<=500)"),
    }
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    for ax, (reg_key, reg_label, _, sizes) in zip(axes, regimes):
        for algo_key in ("tarjan", "kosaraju", "gabow", "naive_bfs"):
            pts = summary[reg_key].get(algo_key, [])
            if not pts:
                continue
            xs = [p["n"] for p in pts]
            ys = [p["median_ms"] for p in pts]
            lo = [p["p25_ms"] for p in pts]
            hi = [p["p75_ms"] for p in pts]
            col, ls, mk, lbl = styles[algo_key]
            ax.plot(xs, ys, color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5, label=lbl)
            ax.fill_between(xs, lo, hi, color=col, alpha=0.14)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.xaxis.set_major_formatter(ticker.ScalarFormatter())
        ax.xaxis.set_minor_formatter(ticker.NullFormatter())
        ax.set_title(reg_label, fontsize=11, fontweight="bold")
        ax.set_xlabel("Vertices (V)", fontsize=10)
        ax.grid(True, which="both", alpha=0.25)
    axes[0].set_ylabel("Runtime (ms, median & IQR)", fontsize=10)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.99))
    fig.suptitle("Strongly Connected Components (SCC): 4-Algorithm Empirical Scaling (5 instances x 5 repeats)", fontsize=12.5, fontweight="bold", y=1.04)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(ASSETS_DIR / "benchmark.png", bbox_inches="tight", dpi=160)
    plt.close(fig)
    print(f"P01 V2 SCC benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run_benchmark()
