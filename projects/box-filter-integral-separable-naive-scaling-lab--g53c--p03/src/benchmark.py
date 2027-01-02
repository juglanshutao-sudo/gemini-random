"""V2 Benchmark: 2D Box Blur against exact math.fsum reference (clean log error axis, interleaved 3x5)."""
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

from src.box_algos import (
    naive_2d_box,
    separable_1d_box,
    sliding_separable_box,
    integral_image_box,
    exact_fsum_2d_box,
)

ROOT = Path(__file__).resolve().parents[1]
ALGOS = [
    ("naive_2d", "Naive 2D O(N²r²)", naive_2d_box),
    ("sep_1d", "Separable 1D+1D O(N²r)", separable_1d_box),
    ("sliding", "Sliding Separable O(N²)", sliding_separable_box),
    ("integral", "Integral Image SAT O(N²)", integral_image_box),
]
RADII = [1, 3, 7, 15]
SIDE = 52
REGIMES = ["unit_random", "high_offset_1e9", "alternating_spike"]


def make_grid(regime: str, n: int, seed: int):
    rng = random.Random(seed)
    if regime == "unit_random":
        return [[rng.random() for _ in range(n)] for _ in range(n)]
    if regime == "high_offset_1e9":
        return [[1e9 + rng.random() for _ in range(n)] for _ in range(n)]
    g = [[rng.uniform(-1.0, 1.0) for _ in range(n)] for _ in range(n)]
    for y in range(n):
        for x in range(n):
            if (x + y) % 7 == 0:
                g[y][x] = 1e8 if (x % 2 == 0) else -1e8
    return g


def run():
    rows = []
    for regime in REGIMES:
        grids = [make_grid(regime, SIDE, 300 + i) for i in range(3)]
        for r in RADII:
            refs = [exact_fsum_2d_box(g, r) for g in grids]
            errs = {k: 0.0 for k, _, _ in ALGOS}
            rel_errs = {k: 0.0 for k, _, _ in ALGOS}
            for g, ref in zip(grids, refs):
                for key, _, fn in ALGOS:
                    out = fn(g, r)
                    for y in range(SIDE):
                        for x in range(SIDE):
                            e = abs(out[y][x] - ref[y][x])
                            if e > errs[key]:
                                errs[key] = e
                            re_v = e / max(1.0, abs(ref[y][x]))
                            if re_v > rel_errs[key]:
                                rel_errs[key] = re_v
                    if regime == "unit_random":
                        assert errs[key] < 1e-12, f"unit_random drift too high in {key}: {errs[key]}"
            reps_map = {}
            for key, _, fn in ALGOS:
                t0 = time.perf_counter()
                fn(grids[0], r)
                dt = time.perf_counter() - t0
                reps_map[key] = max(1, min(40, int(0.020 / max(dt, 1e-6))))
            samples = {k: [] for k, _, _ in ALGOS}
            gc.disable()
            try:
                for rnd in range(5):
                    for idx, g in enumerate(grids):
                        order = list(ALGOS)
                        random.Random(rnd * 37 + idx).shuffle(order)
                        for key, _, fn in order:
                            reps = reps_map[key]
                            s0 = time.perf_counter()
                            for _ in range(reps):
                                fn(g, r)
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
                    "max_abs_err": float(f"{errs[key]:.6e}"),
                    "max_rel_err": float(f"{rel_errs[key]:.6e}"),
                })

    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    with open(data_dir / "benchmark_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(data_dir / "benchmark_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "meta": {"side": SIDE, "radii": RADII, "instances": 3, "rounds": 5, "reference": "math.fsum", "interleaved": True, "gc_disabled": True, "python": platform.python_version()},
            "rows": rows,
        }, f, indent=2)

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.9), sharex=True)
    styles = {
        "naive_2d": ("#d62728", "s", "--"),
        "sep_1d": ("#ff7f0e", "^", "-."),
        "sliding": ("#1f77b4", "o", "-"),
        "integral": ("#2ca02c", "D", ":"),
    }
    titles = {
        "unit_random": "Unit Uniform [0, 1]",
        "high_offset_1e9": "High Offset (1e9 + [0, 1])",
        "alternating_spike": "Cancellation Spikes (±1e8)",
    }
    for col, regime in enumerate(REGIMES):
        ax_t, ax_e = axes[0, col], axes[1, col]
        for key, label, _ in ALGOS:
            sub = [row for row in rows if row["regime"] == regime and row["algo"] == key]
            xs = [row["radius"] for row in sub]
            ys = [row["median_ms"] for row in sub]
            q1s = [row["q1_ms"] for row in sub]
            q3s = [row["q3_ms"] for row in sub]
            es = [max(row["max_abs_err"], 1e-17) for row in sub]
            c, mk, ls = styles[key]
            ax_t.plot(xs, ys, color=c, marker=mk, linestyle=ls, linewidth=2, label=label)
            ax_t.fill_between(xs, q1s, q3s, color=c, alpha=0.14)
            ax_e.plot(xs, es, color=c, marker=mk, linestyle=ls, linewidth=2)
        ax_t.set_yscale("log")
        ax_t.set_title(titles[regime], fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_e.set_yscale("log")
        ax_e.grid(True, which="both", alpha=0.25)
        ax_e.set_xticks(RADII)
        ax_e.set_xlabel("Box Radius r (k = 2r+1)")
        if col == 0:
            ax_t.set_ylabel("Filter Time (ms, median & IQR)")
            ax_e.set_ylabel("Max Abs Error vs math.fsum (log)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945), fontsize=9.3)
    fig.suptitle("2D Box Filter (Pure Python, 52×52, Interleaved 3×5): O(1)-in-r Speedup vs math.fsum Drift", fontsize=11.8, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P03 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
