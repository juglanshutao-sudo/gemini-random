"""V2 Benchmark: 2D Median Filtering (interleaved 3x5, mae_vs_exact, overlap annotation)."""
import csv
import gc
import json
import platform
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.median_algos import (
    naive_sort_median,
    quickselect_median,
    huang_histogram_median,
    separable_approx_median,
    mae_score,
)

ROOT = Path(__file__).resolve().parents[1]
ALGOS = [
    ("naive_sort", "Naive Sort 2D (C Timsort, exact)", naive_sort_median),
    ("quickselect", "Quickselect 2D (Python, exact)", quickselect_median),
    ("huang_hist", "Huang Sliding Hist O(r) (exact)", huang_histogram_median),
    ("sep_approx", "Separable 1D+1D (approx)", separable_approx_median),
]
RADII = [1, 2, 4, 6]
SIDE = 44
REGIMES = ["sp_10pct", "sp_30pct", "edge_blocks_20pct"]


def make_pair(regime: str, n: int, seed: int):
    rng = random.Random(seed)
    clean = [[0] * n for _ in range(n)]
    if regime == "edge_blocks_20pct":
        for y in range(n):
            for x in range(n):
                clean[y][x] = 220 if ((y // 11 + x // 11) % 2 == 0) else 35
        prob = 0.20
    else:
        for y in range(n):
            for x in range(n):
                clean[y][x] = int(40 + 170 * (x + y) / (2 * n - 2))
        prob = 0.10 if regime == "sp_10pct" else 0.30
    noisy = [list(row) for row in clean]
    for y in range(n):
        for x in range(n):
            u = rng.random()
            if u < prob * 0.5:
                noisy[y][x] = 0
            elif u < prob:
                noisy[y][x] = 255
    return clean, noisy


def run():
    rows = []
    for regime in REGIMES:
        pairs = [make_pair(regime, SIDE, 200 + i) for i in range(3)]
        for r in RADII:
            exact_refs = [naive_sort_median(noisy, r) for _, noisy in pairs]
            maes_clean = {k: [] for k, _, _ in ALGOS}
            maes_exact = {k: [] for k, _, _ in ALGOS}
            for (clean, noisy), ref in zip(pairs, exact_refs):
                for key, _, fn in ALGOS:
                    out = fn(noisy, r)
                    if key != "sep_approx":
                        assert out == ref
                    maes_clean[key].append(mae_score(out, clean))
                    maes_exact[key].append(mae_score(out, ref))
            reps_map = {}
            for key, _, fn in ALGOS:
                t0 = time.perf_counter()
                fn(pairs[0][1], r)
                dt = time.perf_counter() - t0
                reps_map[key] = max(1, min(30, int(0.020 / max(dt, 1e-6))))
            samples = {k: [] for k, _, _ in ALGOS}
            gc.disable()
            try:
                for rnd in range(5):
                    for idx, (_, noisy) in enumerate(pairs):
                        order = list(ALGOS)
                        random.Random(rnd * 29 + idx).shuffle(order)
                        for key, _, fn in order:
                            reps = reps_map[key]
                            s0 = time.perf_counter()
                            for _ in range(reps):
                                fn(noisy, r)
                            samples[key].append(((time.perf_counter() - s0) / reps) * 1000.0)
            finally:
                gc.enable()
            for key, label, _ in ALGOS:
                q1, med, q3 = statistics.quantiles(samples[key], n=4)
                rows.append({
                    "regime": regime,
                    "radius": r,
                    "side": SIDE,
                    "algo": key,
                    "label": label,
                    "median_ms": round(med, 4),
                    "q1_ms": round(q1, 4),
                    "q3_ms": round(q3, 4),
                    "reps": reps_map[key],
                    "n_samples": len(samples[key]),
                    "mae_vs_clean": round(statistics.mean(maes_clean[key]), 4),
                    "mae_vs_exact": round(statistics.mean(maes_exact[key]), 4),
                })

    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    with open(data_dir / "benchmark_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(data_dir / "benchmark_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "meta": {"side": SIDE, "radii": RADII, "instances": 3, "rounds": 5, "interleaved": True, "gc_disabled": True, "python": platform.python_version()},
            "rows": rows,
        }, f, indent=2)

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.9), sharex=True)
    styles = {
        "naive_sort": ("#d62728", "s", "--"),
        "quickselect": ("#ff7f0e", "^", "-."),
        "huang_hist": ("#2ca02c", "D", "-"),
        "sep_approx": ("#1f77b4", "o", ":"),
    }
    titles = {
        "sp_10pct": "Gradient + 10% Salt & Pepper",
        "sp_30pct": "Gradient + 30% Salt & Pepper",
        "edge_blocks_20pct": "Sharp Checker + 20% S&P",
    }
    for col, regime in enumerate(REGIMES):
        ax_t, ax_m = axes[0, col], axes[1, col]
        for key, label, _ in ALGOS:
            sub = [row for row in rows if row["regime"] == regime and row["algo"] == key]
            xs = [row["radius"] for row in sub]
            ys = [row["median_ms"] for row in sub]
            q1s = [row["q1_ms"] for row in sub]
            q3s = [row["q3_ms"] for row in sub]
            ms = [row["mae_vs_clean"] for row in sub]
            c, mk, ls = styles[key]
            ax_t.plot(xs, ys, color=c, marker=mk, linestyle=ls, linewidth=2, label=label)
            ax_t.fill_between(xs, q1s, q3s, color=c, alpha=0.14)
            ax_m.plot(xs, ms, color=c, marker=mk, linestyle=ls, linewidth=2)
        ax_t.set_yscale("log")
        ax_t.set_title(titles[regime], fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_m.grid(True, which="both", alpha=0.25)
        ax_m.set_xticks(RADII)
        ax_m.set_xlabel("Kernel Radius r (k = 2r+1)")
        if col == 0:
            ax_t.set_ylabel("Filter Time (ms, median & IQR)")
            ax_m.set_ylabel("Denoised MAE vs Clean (0-255)")
            ax_m.text(0.05, 0.85, "3 exact algos coincide (identical MAE)", transform=ax_m.transAxes, fontsize=8.3, color="#333", bbox=dict(boxstyle="round,pad=0.25", fc="#f7f7f7", ec="#ccc"))
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945), fontsize=9.0)
    fig.suptitle("2D Median Filtering (Pure Python, 44×44, Interleaved 3×5): Runtime Scaling vs Denoising MAE", fontsize=11.8, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P02 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
