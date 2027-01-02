"""Benchmark 2D morphological dilation scaling across structuring element radii r."""
import csv
import gc
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.morph_algos import (
    naive_2d_dilate,
    separable_1d_dilate,
    deque_separable_dilate,
    vanherk_dilate,
)

ROOT = Path(__file__).resolve().parents[1]
ALGOS = [
    ("naive_2d", "Naive 2D O(N^2 r^2)", naive_2d_dilate),
    ("sep_1d", "Separable 1D+1D O(N^2 r)", separable_1d_dilate),
    ("deque", "Monotonic Deque O(N^2)", deque_separable_dilate),
    ("vanherk", "Van Herk Prefix-Suffix O(N^2)", vanherk_dilate),
]
RADII = [1, 3, 6, 12]
SIDE = 48
REGIMES = ["binary_blobs", "smooth_gradient", "random_noise"]


def make_image(regime: str, n: int, seed: int):
    rng = random.Random(seed)
    if regime == "binary_blobs":
        g = [[0.0] * n for _ in range(n)]
        for _ in range(18):
            cy, cx = rng.randrange(n), rng.randrange(n)
            rad = rng.randint(1, 4)
            for y in range(max(0, cy - rad), min(n, cy + rad + 1)):
                for x in range(max(0, cx - rad), min(n, cx + rad + 1)):
                    if (y - cy) ** 2 + (x - cx) ** 2 <= rad * rad:
                        g[y][x] = 1.0
        return g
    if regime == "smooth_gradient":
        return [
            [math.sin(0.18 * y + seed) * math.cos(0.15 * x) + 0.02 * (x + y) for x in range(n)]
            for y in range(n)
        ]
    return [[rng.random() for _ in range(n)] for _ in range(n)]


def measure_ms(fn, grid, r):
    # Warmup
    res = fn(grid, r)
    # Adaptive batching to eliminate sub-ms OS tick jitter
    gc.disable()
    try:
        t0 = time.perf_counter()
        fn(grid, r)
        dt = time.perf_counter() - t0
        reps = max(1, min(20, int(0.012 / max(dt, 1e-6))))
        samples = []
        for _ in range(4):
            s0 = time.perf_counter()
            for _ in range(reps):
                fn(grid, r)
            samples.append(((time.perf_counter() - s0) / reps) * 1000.0)
        return res, samples
    finally:
        gc.enable()


def run():
    rows = []
    for regime in REGIMES:
        imgs = [make_image(regime, SIDE, 100 + i) for i in range(3)]
        for r in RADII:
            refs = [naive_2d_dilate(im, r) for im in imgs]
            for key, label, fn in ALGOS:
                all_ms = []
                max_diff = 0.0
                for im, ref in zip(imgs, refs):
                    out, s = measure_ms(fn, im, r)
                    all_ms.extend(s)
                    for y in range(SIDE):
                        for x in range(SIDE):
                            d = abs(out[y][x] - ref[y][x])
                            if d > max_diff:
                                max_diff = d
                assert max_diff == 0.0, f"Exactness mismatch in {key} r={r}: {max_diff}"
                q1, med, q3 = statistics.quantiles(all_ms, n=4)
                rows.append({
                    "regime": regime,
                    "radius": r,
                    "window_k": 2 * r + 1,
                    "side": SIDE,
                    "algo": key,
                    "label": label,
                    "median_ms": round(med, 4),
                    "q1_ms": round(q1, 4),
                    "q3_ms": round(q3, 4),
                    "max_abs_err": max_diff,
                })

    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    with open(data_dir / "benchmark_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    summary = {
        "meta": {"side": SIDE, "radii": RADII, "instances": 3, "reps": 4, "gc_disabled": True},
        "rows": rows,
    }
    with open(data_dir / "benchmark_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Plot 2x3: top = runtime (ms, log), bottom = speedup over naive_2d
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.8), sharex=True)
    styles = {
        "naive_2d": ("#d62728", "s", "--"),
        "sep_1d": ("#ff7f0e", "^", "-."),
        "deque": ("#1f77b4", "o", "-"),
        "vanherk": ("#2ca02c", "D", ":"),
    }
    titles = {
        "binary_blobs": "Binary Blobs (48x48)",
        "smooth_gradient": "Smooth Gradient (48x48)",
        "random_noise": "Uniform Random Noise (48x48)",
    }
    for col, regime in enumerate(REGIMES):
        ax_t = axes[0, col]
        ax_s = axes[1, col]
        naive_map = {
            row["radius"]: row["median_ms"]
            for row in rows
            if row["regime"] == regime and row["algo"] == "naive_2d"
        }
        for key, label, _ in ALGOS:
            sub = [row for row in rows if row["regime"] == regime and row["algo"] == key]
            xs = [row["radius"] for row in sub]
            ys = [row["median_ms"] for row in sub]
            q1s = [row["q1_ms"] for row in sub]
            q3s = [row["q3_ms"] for row in sub]
            c, m, ls = styles[key]
            ax_t.plot(xs, ys, color=c, marker=m, linestyle=ls, linewidth=2, label=label)
            ax_t.fill_between(xs, q1s, q3s, color=c, alpha=0.14)
            sp = [naive_map[x] / y for x, y in zip(xs, ys)]
            ax_s.plot(xs, sp, color=c, marker=m, linestyle=ls, linewidth=2)
        ax_t.set_yscale("log")
        ax_t.set_title(titles[regime], fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_s.set_yscale("log")
        ax_s.grid(True, which="both", alpha=0.25)
        ax_s.set_xticks(RADII)
        ax_s.set_xlabel("Structuring Element Radius r (k = 2r+1)")
        if col == 0:
            ax_t.set_ylabel("Dilation Time (ms, median & IQR)")
            ax_s.set_ylabel("Speedup vs Naive 2D (x)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945), fontsize=9.5)
    fig.suptitle("2D Morphological Dilation (Pure Python, 48x48): Exact O(1)-in-r Scaling vs Naive", fontsize=12, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    assets_dir = ROOT / "assets"
    assets_dir.mkdir(exist_ok=True)
    fig.savefig(assets_dir / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P01 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
