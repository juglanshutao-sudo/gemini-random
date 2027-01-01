"""Empirical scaling & inertia-quality benchmark for 4 K-Means algorithms."""

import csv
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.kmeans_algos import lloyd_random, kmeans_pp, elkan_kmeans_pp, minibatch_kmeans

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"


def gen_blobs(n: int, k: int, seed: int) -> list[tuple[float, float]]:
    rng = random.Random(seed)
    centers = [(rng.uniform(-40, 40), rng.uniform(-40, 40)) for _ in range(k)]
    pts = []
    for i in range(n):
        cx, cy = centers[i % k]
        pts.append((cx + rng.gauss(0, 1.2), cy + rng.gauss(0, 1.2)))
    rng.shuffle(pts)
    return pts


def gen_anisotropic(n: int, k: int, seed: int) -> list[tuple[float, float]]:
    rng = random.Random(seed)
    centers = [(rng.uniform(-30, 30), rng.uniform(-30, 30)) for _ in range(k)]
    pts = []
    for i in range(n):
        cx, cy = centers[i % k]
        u = rng.gauss(0, 4.5)
        v = rng.gauss(0, 0.4)
        pts.append((cx + u * 0.8 - v * 0.6, cy + u * 0.6 + v * 0.8))
    rng.shuffle(pts)
    return pts


def gen_high_k_grid(n: int, k: int, seed: int) -> list[tuple[float, float]]:
    rng = random.Random(seed)
    return [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(n)]


def quartiles(vals: list[float]) -> tuple[float, float, float]:
    s = sorted(vals)
    q = statistics.quantiles(s, n=4)
    return q[0], statistics.median(s), q[2]


def run_benchmark() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    regimes = [
        ("gaussian_blobs", "Well-Separated Blobs (K=8)", gen_blobs, 8, [200, 400, 800, 1600]),
        ("anisotropic", "Anisotropic Clusters (K=8)", gen_anisotropic, 8, [200, 400, 800, 1600]),
        ("high_k_uniform", "High-K Uniform Field (K=24)", gen_high_k_grid, 24, [200, 400, 800, 1600]),
    ]
    algos = [
        ("lloyd_random", "Lloyd (Random Init)", lloyd_random),
        ("kmeans_pp", "K-Means++ (Lloyd)", kmeans_pp),
        ("elkan_pp", "Elkan Exact (K-Means++)", elkan_kmeans_pp),
        ("minibatch", "Mini-Batch (b=64)", minibatch_kmeans),
    ]

    rows = []
    summary: dict = {}
    repeats = 5

    for reg_key, reg_label, gen_fn, k, sizes in regimes:
        summary[reg_key] = {}
        for n in sizes:
            instances = [gen_fn(n, k, 6100 + i * 73 + n) for i in range(5)]
            # Verify Elkan == K-Means++ exact inertia on all 5 instances
            for idx, inst in enumerate(instances):
                _, l_pp, in_pp, _ = kmeans_pp(inst, k=k, max_iter=25, seed=100 + idx)
                _, l_el, in_el, _ = elkan_kmeans_pp(inst, k=k, max_iter=25, seed=100 + idx)
                assert abs(in_pp - in_el) <= 1e-5 * max(1.0, in_pp), f"Elkan mismatch: {in_pp} vs {in_el}"

            for algo_key, algo_label, fn in algos:
                t_samples = []
                in_samples = []
                for idx, inst in enumerate(instances):
                    best_t = None
                    last_in = 0.0
                    for _ in range(repeats):
                        t0 = time.perf_counter()
                        _, _, inertia, _ = fn(inst, k=k, max_iter=25, seed=100 + idx)
                        dt = (time.perf_counter() - t0) * 1000.0
                        if best_t is None or dt < best_t:
                            best_t = dt
                        last_in = inertia
                    t_samples.append(best_t)
                    in_samples.append(last_in / n)  # MSE per point
                p25, med, p75 = quartiles(t_samples)
                i25, imed, i75 = quartiles(in_samples)
                rows.append({
                    "regime": reg_key,
                    "n": n,
                    "k": k,
                    "algorithm": algo_key,
                    "median_ms": round(med, 4),
                    "p25_ms": round(p25, 4),
                    "p75_ms": round(p75, 4),
                    "mse_med": round(imed, 4),
                })
                summary[reg_key].setdefault(algo_key, []).append({
                    "n": n, "median_ms": round(med, 4), "p25_ms": round(p25, 4), "p75_ms": round(p75, 4),
                    "mse_med": round(imed, 4), "mse_p25": round(i25, 4), "mse_p75": round(i75, 4),
                })

    csv_path = DATA_DIR / "benchmark_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "n", "k", "algorithm", "median_ms", "p25_ms", "p75_ms", "mse_med"])
        w.writeheader()
        w.writerows(rows)
    (DATA_DIR / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    styles = {
        "lloyd_random": ("#d62728", "--", "s", "Lloyd (Random Init)"),
        "kmeans_pp": ("#1f77b4", "-", "o", "K-Means++ (Lloyd)"),
        "elkan_pp": ("#2ca02c", "-.", "^", "Elkan Exact (K-Means++)"),
        "minibatch": ("#ff7f0e", ":", "D", "Mini-Batch (b=64)"),
    }
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 7.6), dpi=160, sharex="col")
    for col_idx, (reg_key, reg_label, _, k, sizes) in enumerate(regimes):
        ax_t = axes[0, col_idx]
        ax_q = axes[1, col_idx]
        for algo_key in ("lloyd_random", "kmeans_pp", "elkan_pp", "minibatch"):
            pts = summary[reg_key][algo_key]
            xs = [p["n"] for p in pts]
            col, ls, mk, lbl = styles[algo_key]
            ax_t.plot(xs, [p["median_ms"] for p in pts], color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5, label=lbl)
            ax_t.fill_between(xs, [p["p25_ms"] for p in pts], [p["p75_ms"] for p in pts], color=col, alpha=0.14)
            ax_q.plot(xs, [p["mse_med"] for p in pts], color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5)
            ax_q.fill_between(xs, [p["mse_p25"] for p in pts], [p["mse_p75"] for p in pts], color=col, alpha=0.14)
        ax_t.set_yscale("log")
        ax_t.set_title(reg_label, fontsize=11, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_q.set_xscale("log")
        ax_q.set_xticks(sizes)
        ax_q.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax_q.set_xlabel("Points (N)", fontsize=10)
        ax_q.grid(True, which="both", alpha=0.25)
    axes[0, 0].set_ylabel("Runtime (ms, median & IQR)", fontsize=10)
    axes[1, 0].set_ylabel("Per-Point MSE (Inertia / N)", fontsize=10)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.99))
    fig.suptitle("K-Means Initialization & Acceleration: Runtime vs. Clustering Quality (5 instances x 5 repeats)", fontsize=12.5, fontweight="bold", y=1.03)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(ASSETS_DIR / "benchmark.png", bbox_inches="tight", dpi=160)
    plt.close(fig)
    print(f"P02 K-Means benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run_benchmark()
