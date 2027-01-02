"""V2 Benchmark: 2D Morphological Dilation (interleaved, kernel-only, gc.disable, 3x6 samples)."""
import csv
import gc
import json
import math
import platform
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.morph_algos import (
    _naive_2d_core,
    _apply_separable_core,
    _dilate_1d_naive,
    _dilate_1d_deque,
    _dilate_1d_vanherk,
    naive_2d_dilate,
    separable_1d_dilate,
    deque_separable_dilate,
    vanherk_dilate,
)

ROOT = Path(__file__).resolve().parents[1]
ALGOS = [
    ("naive_2d", "Naive 2D O(N²r²)", _naive_2d_core),
    ("sep_1d", "Separable 1D+1D O(N²r)", lambda g, r: _apply_separable_core(g, r, _dilate_1d_naive)),
    ("deque", "Monotonic Deque O(N²)", lambda g, r: _apply_separable_core(g, r, _dilate_1d_deque)),
    ("vanherk", "Van Herk Prefix-Suffix O(N²)", lambda g, r: _apply_separable_core(g, r, _dilate_1d_vanherk)),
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


def run():
    rows = []
    for regime in REGIMES:
        imgs = [make_image(regime, SIDE, 100 + i) for i in range(3)]
        for r in RADII:
            refs = [naive_2d_dilate(im, r) for im in imgs]
            # Verify exactness via validated public APIs
            for im, ref in zip(imgs, refs):
                assert separable_1d_dilate(im, r) == ref
                assert deque_separable_dilate(im, r) == ref
                assert vanherk_dilate(im, r) == ref
            # Calibrate reps per algo
            reps_map = {}
            for key, _, fn in ALGOS:
                for _ in range(2):
                    fn(imgs[0], r)
                t0 = time.perf_counter()
                fn(imgs[0], r)
                dt = time.perf_counter() - t0
                reps_map[key] = max(1, min(60, int(0.020 / max(dt, 1e-6))))
            # Interleaved rounds across algorithms and instances
            samples = {key: [] for key, _, _ in ALGOS}
            gc.disable()
            try:
                for rnd in range(5):
                    for inst_idx, im in enumerate(imgs):
                        order = list(ALGOS)
                        random.Random(rnd * 31 + inst_idx).shuffle(order)
                        for key, _, fn in order:
                            reps = reps_map[key]
                            s0 = time.perf_counter()
                            for _ in range(reps):
                                fn(im, r)
                            samples[key].append(((time.perf_counter() - s0) / reps) * 1000.0)
            finally:
                gc.enable()
            for key, label, _ in ALGOS:
                q1, med, q3 = statistics.quantiles(samples[key], n=4)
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
                    "reps": reps_map[key],
                    "n_samples": len(samples[key]),
                    "max_abs_err": 0.0,
                })

    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    with open(data_dir / "benchmark_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(data_dir / "benchmark_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "meta": {
                "side": SIDE, "radii": RADII, "instances": 3, "rounds": 5,
                "interleaved": True, "kernel_only": True, "gc_disabled": True,
                "python": platform.python_version(),
            },
            "rows": rows,
        }, f, indent=2)

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.9), sharex=True)
    styles = {
        "naive_2d": ("#d62728", "s", "--"),
        "sep_1d": ("#ff7f0e", "^", "-."),
        "deque": ("#1f77b4", "o", "-"),
        "vanherk": ("#2ca02c", "D", ":"),
    }
    titles = {
        "binary_blobs": "Binary Blobs (48×48)",
        "smooth_gradient": "Smooth Gradient (48×48)",
        "random_noise": "Uniform Random Noise (48×48)",
    }
    for col, regime in enumerate(REGIMES):
        ax_t, ax_s = axes[0, col], axes[1, col]
        naive_map = {row["radius"]: row["median_ms"] for row in rows if row["regime"] == regime and row["algo"] == "naive_2d"}
        for key, label, _ in ALGOS:
            sub = [row for row in rows if row["regime"] == regime and row["algo"] == key]
            xs = [row["radius"] for row in sub]
            ys = [row["median_ms"] for row in sub]
            q1s = [row["q1_ms"] for row in sub]
            q3s = [row["q3_ms"] for row in sub]
            c, m, ls = styles[key]
            ax_t.plot(xs, ys, color=c, marker=m, linestyle=ls, linewidth=2, label=label)
            ax_t.fill_between(xs, q1s, q3s, color=c, alpha=0.14)
            ax_s.plot(xs, [naive_map[x] / y for x, y in zip(xs, ys)], color=c, marker=m, linestyle=ls, linewidth=2)
        ax_t.set_yscale("log")
        ax_t.set_title(titles[regime], fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_s.set_yscale("log")
        ax_s.grid(True, which="both", alpha=0.25)
        ax_s.set_xticks(RADII)
        ax_s.set_xlabel("Structuring Element Radius r (k = 2r+1)")
        if col == 0:
            ax_t.set_ylabel("Kernel Time (ms, median & IQR)")
            ax_s.set_ylabel("Speedup vs Naive 2D (×)")
            ax_s.text(0.05, 0.86, "All 4 exact (max_abs_err = 0.0)", transform=ax_s.transAxes, fontsize=8.5, color="#333", bbox=dict(boxstyle="round,pad=0.25", fc="#f7f7f7", ec="#ccc"))
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945), fontsize=9.5)
    fig.suptitle("2D Morphological Dilation (Pure Python, 48×48, Interleaved 3×5): O(1)-in-r Scaling vs Naive", fontsize=11.8, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P01 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
