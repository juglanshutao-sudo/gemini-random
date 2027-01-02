"""V2 empirical scaling benchmark for 1-NN spatial search: reports BOTH Query Batch Time and Total Time (Build + Queries)."""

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

from src.nn_algos import BruteForceNN, KDTreeNN, BallTreeNN, UniformGrid2DNN

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"


def gen_2d_uniform(n: int, qn: int, seed: int):
    rng = random.Random(seed)
    return [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(n)], [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(qn)]


def gen_2d_clustered(n: int, qn: int, seed: int):
    rng = random.Random(seed)
    centers = [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(8)]
    pts = [(centers[i % 8][0] + rng.gauss(0, 1.5), centers[i % 8][1] + rng.gauss(0, 1.5)) for i in range(n)]
    qs = [(centers[i % 8][0] + rng.gauss(0, 2.0), centers[i % 8][1] + rng.gauss(0, 2.0)) for i in range(qn)]
    return pts, qs


def gen_12d_uniform(n: int, qn: int, seed: int):
    rng = random.Random(seed)
    return [tuple(rng.uniform(0, 1) for _ in range(12)) for _ in range(n)], [tuple(rng.uniform(0, 1) for _ in range(12)) for _ in range(qn)]


def quartiles(vals: list[float]) -> tuple[float, float, float]:
    s = sorted(vals)
    q = statistics.quantiles(s, n=4)
    return q[0], statistics.median(s), q[2]


def run_benchmark() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    qn = 60
    regimes = [
        ("uniform_2d", "2D Uniform (60 queries)", gen_2d_uniform, [200, 500, 1200, 2500, 5000]),
        ("clustered_2d", "2D Clustered Islands (60 queries)", gen_2d_clustered, [200, 500, 1200, 2500, 5000]),
        ("uniform_12d", "12D Uniform — Curse of Dim (60 queries)", gen_12d_uniform, [200, 500, 1200, 2500, 5000]),
    ]
    algos = [
        ("kdtree", "KD-Tree (Median Split)", KDTreeNN, True),
        ("balltree", "Ball-Tree (Sphere Bound)", BallTreeNN, True),
        ("grid2d", "Uniform Grid Hash (2D only)", UniformGrid2DNN, False),
        ("bruteforce", "Brute-Force Linear Scan", BruteForceNN, True),
    ]

    rows = []
    summary: dict = {}
    repeats = 5

    for reg_key, reg_label, gen_fn, sizes in regimes:
        summary[reg_key] = {}
        is_12d = reg_key == "uniform_12d"
        for n in sizes:
            instances = [gen_fn(n, qn, 7100 + i * 89 + n) for i in range(5)]
            refs = [[BruteForceNN(pts).query(q)[1] for q in qs] for pts, qs in instances]

            for algo_key, algo_label, cls, supports_12d in algos:
                if is_12d and not supports_12d:
                    continue
                q_samples, b_samples, tot_samples = [], [], []
                for (pts, qs), ref_ds in zip(instances, refs):
                    t0 = time.perf_counter()
                    idx = cls(pts)
                    build_ms = (time.perf_counter() - t0) * 1000.0
                    for g, r in zip([idx.query(q)[1] for q in qs], ref_ds):
                        assert abs(g - r) <= 1e-9 * max(1.0, r), f"NN mismatch {algo_key} on {reg_key}"
                    best_q = None
                    for _ in range(repeats):
                        tq = time.perf_counter()
                        for q in qs:
                            idx.query(q)
                        dq = (time.perf_counter() - tq) * 1000.0
                        if best_q is None or dq < best_q:
                            best_q = dq
                    b_samples.append(build_ms)
                    q_samples.append(best_q)
                    tot_samples.append(build_ms + best_q)
                p25, med, p75 = quartiles(q_samples)
                b_med = statistics.median(b_samples)
                t25, tmed, t75 = quartiles(tot_samples)
                rec = {
                    "regime": reg_key, "n": n, "algorithm": algo_key,
                    "median_ms": round(med, 4), "p25_ms": round(p25, 4), "p75_ms": round(p75, 4),
                    "build_ms": round(b_med, 4), "total_ms": round(tmed, 4),
                    "total_p25_ms": round(t25, 4), "total_p75_ms": round(t75, 4),
                }
                rows.append(rec)
                summary[reg_key].setdefault(algo_key, []).append({
                    k2: rec[k2] for k2 in ("n", "median_ms", "p25_ms", "p75_ms", "build_ms", "total_ms", "total_p25_ms", "total_p75_ms")
                })

    csv_path = DATA_DIR / "benchmark_results.csv"
    fields = ["regime", "n", "algorithm", "median_ms", "p25_ms", "p75_ms", "build_ms", "total_ms", "total_p25_ms", "total_p75_ms"]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    styles = {
        "kdtree": ("#1f77b4", "-", "o", "KD-Tree (Median Split)"),
        "balltree": ("#2ca02c", "-.", "^", "Ball-Tree (Sphere Bound)"),
        "grid2d": ("#9467bd", ":", "D", "Uniform Grid Hash (2D only)"),
        "bruteforce": ("#d62728", "--", "s", "Brute-Force Linear Scan"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 7.6), dpi=160, sharex="col")
    for col_idx, (reg_key, reg_label, _, sizes) in enumerate(regimes):
        ax_q, ax_tot = axes[0, col_idx], axes[1, col_idx]
        for algo_key in ("kdtree", "balltree", "grid2d", "bruteforce"):
            pts = summary[reg_key].get(algo_key, [])
            if not pts:
                continue
            xs = [p["n"] for p in pts]
            col, ls, mk, lbl = styles[algo_key]
            ax_q.plot(xs, [p["median_ms"] for p in pts], color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5, label=lbl)
            ax_q.fill_between(xs, [p["p25_ms"] for p in pts], [p["p75_ms"] for p in pts], color=col, alpha=0.14)
            ax_tot.plot(xs, [p["total_ms"] for p in pts], color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5)
            ax_tot.fill_between(xs, [p["total_p25_ms"] for p in pts], [p["total_p75_ms"] for p in pts], color=col, alpha=0.14)
        ax_q.set_yscale("log")
        ax_q.set_title(reg_label, fontsize=11, fontweight="bold")
        ax_q.grid(True, which="both", alpha=0.25)
        ax_tot.set_xscale("log")
        ax_tot.set_yscale("log")
        ax_tot.set_xticks(sizes)
        ax_tot.xaxis.set_major_formatter(ticker.ScalarFormatter())
        ax_tot.xaxis.set_minor_formatter(ticker.NullFormatter())
        ax_tot.set_xlabel("Dataset Size (N)", fontsize=10)
        ax_tot.grid(True, which="both", alpha=0.25)
    axes[0, 0].set_ylabel("Query Batch Time (ms, median & IQR)", fontsize=10)
    axes[1, 0].set_ylabel("Total Time: Build + 60 Queries (ms)", fontsize=10)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.99))
    fig.suptitle("Exact 1-NN Spatial Search: Query-Only vs. End-to-End Build+Query Scaling (5 instances x 5 repeats)", fontsize=12.2, fontweight="bold", y=1.03)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(ASSETS_DIR / "benchmark.png", bbox_inches="tight", dpi=160)
    plt.close(fig)
    print(f"P03 V2 NN benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run_benchmark()
