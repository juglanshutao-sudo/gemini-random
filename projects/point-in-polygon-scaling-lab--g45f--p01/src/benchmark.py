"""Single-threaded CPU-time scaling benchmark for Point-in-Polygon algorithms."""

from __future__ import annotations

import gc
import json
import platform
import random
import statistics
import time
from pathlib import Path
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.algorithms import (
    make_regular_convex,
    make_star_concave,
    pip_bbox_ray,
    pip_convex_binary,
    pip_ray_casting,
    pip_winding_number,
    polygon_bbox,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

SIZES = [64, 256, 1024, 4096]
N_QUERIES = 64
REPEATS = 9
TARGET_CPU_S = 0.015


def _measure_us(fn: Callable[[], int], n_queries: int) -> dict[str, float | int]:
    fn()
    gc.collect()
    cal: list[float] = []
    for _ in range(3):
        t0 = time.process_time()
        fn()
        cal.append(max(time.process_time() - t0, 1e-9))
    dt = statistics.median(cal)
    loops = max(1, min(50000, int(TARGET_CPU_S / dt)))
    samples: list[float] = []
    for _ in range(REPEATS):
        s0 = time.process_time()
        for _ in range(loops):
            fn()
        s1 = time.process_time()
        samples.append(((s1 - s0) / (loops * n_queries)) * 1e6)
    samples.sort()
    q1 = statistics.median(samples[: len(samples) // 2])
    q3 = statistics.median(samples[(len(samples) + 1) // 2 :])
    return {
        "median_us": statistics.median(samples),
        "q1_us": q1,
        "q3_us": q3,
        "iqr_us": q3 - q1,
        "loops": loops,
    }


def _count_batch(fn: Callable, qs: list[tuple[float, float]], poly, bbox=None) -> int:
    hits = 0
    if bbox is None:
        for q in qs:
            if fn(q, poly):
                hits += 1
    else:
        for q in qs:
            if fn(q, poly, bbox):
                hits += 1
    return hits


def run_benchmark() -> dict:
    rng = random.Random(4501)
    regimes = {
        "convex_near": [],
        "star_concave": [],
        "far_field_75_out": [],
    }
    bbox_build_us: dict[str, float] = {}
    for v in SIZES:
        c_poly = make_regular_convex(v, 100.0)
        c_bbox = polygon_bbox(c_poly)
        s_poly = make_star_concave(v, 100.0, 45.0)
        s_bbox = polygon_bbox(s_poly)
        bbox_build_us[str(v)] = round(float(_measure_us(lambda p=c_poly: len(polygon_bbox(p)), 1)["median_us"]), 4)

        near_qs = [(rng.uniform(-110, 110), rng.uniform(-110, 110)) for _ in range(N_QUERIES)]
        far_qs = [
            (rng.uniform(-90, 90), rng.uniform(-90, 90))
            if i % 4 == 0
            else (rng.uniform(150, 500) * rng.choice((-1, 1)), rng.uniform(150, 500) * rng.choice((-1, 1)))
            for i in range(N_QUERIES)
        ]

        def _reject_rate(qs, bb) -> float:
            rej = sum(1 for x, y in qs if x < bb[0] or x > bb[2] or y < bb[1] or y > bb[3])
            return round(rej / len(qs), 4)

        row1 = {"vertices": v, "bbox_reject_rate": _reject_rate(near_qs, c_bbox), "algorithms": {}}
        for name, fn in [
            ("Ray Casting", lambda qs=near_qs, p=c_poly: _count_batch(pip_ray_casting, qs, p)),
            ("Winding Number", lambda qs=near_qs, p=c_poly: _count_batch(pip_winding_number, qs, p)),
            ("BBox + Ray", lambda qs=near_qs, p=c_poly, b=c_bbox: _count_batch(pip_bbox_ray, qs, p, b)),
            ("Convex Binary O(log V)", lambda qs=near_qs, p=c_poly: _count_batch(pip_convex_binary, qs, p)),
        ]:
            row1["algorithms"][name] = _measure_us(fn, N_QUERIES)
        regimes["convex_near"].append(row1)

        row2 = {"vertices": v, "bbox_reject_rate": _reject_rate(near_qs, s_bbox), "algorithms": {}}
        for name, fn in [
            ("Ray Casting", lambda qs=near_qs, p=s_poly: _count_batch(pip_ray_casting, qs, p)),
            ("Winding Number", lambda qs=near_qs, p=s_poly: _count_batch(pip_winding_number, qs, p)),
            ("BBox + Ray", lambda qs=near_qs, p=s_poly, b=s_bbox: _count_batch(pip_bbox_ray, qs, p, b)),
        ]:
            row2["algorithms"][name] = _measure_us(fn, N_QUERIES)
        regimes["star_concave"].append(row2)

        row3 = {"vertices": v, "bbox_reject_rate": _reject_rate(far_qs, c_bbox), "algorithms": {}}
        for name, fn in [
            ("Ray Casting", lambda qs=far_qs, p=c_poly: _count_batch(pip_ray_casting, qs, p)),
            ("Winding Number", lambda qs=far_qs, p=c_poly: _count_batch(pip_winding_number, qs, p)),
            ("BBox + Ray", lambda qs=far_qs, p=c_poly, b=c_bbox: _count_batch(pip_bbox_ray, qs, p, b)),
            ("Convex Binary O(log V)", lambda qs=far_qs, p=c_poly: _count_batch(pip_convex_binary, qs, p)),
        ]:
            row3["algorithms"][name] = _measure_us(fn, N_QUERIES)
        regimes["far_field_75_out"].append(row3)

    payload = {
        "benchmark": "point-in-polygon-scaling-lab",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "sizes": SIZES,
        "n_queries": N_QUERIES,
        "repeats": REPEATS,
        "bbox_build_us": bbox_build_us,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    styles = {
        "Ray Casting": ("#0072B2", "o", "-", "Ray Casting"),
        "Winding Number": ("#E69F00", "s", "--", "Winding Number"),
        "BBox + Ray": ("#009E73", "^", "-.", "BBox + Ray (Amortized)"),
        "Convex Binary O(log V)": ("#CC79A7", "D", ":", r"Convex Binary $O(\log V)$"),
    }
    titles = [
        ("convex_near", "Convex Polygon (Near Queries)"),
        ("star_concave", "Star Concave Polygon (Non-Convex)"),
        ("far_field_75_out", "Far-Field Queries (75% Exterior)"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.9), sharey=True)
    for ax, (key, title) in zip(axes, titles):
        rows = payload["regimes"][key]
        for alg, (color, marker, ls, label) in styles.items():
            pts = [(r["vertices"], r["algorithms"][alg]) for r in rows if alg in r["algorithms"]]
            if not pts:
                continue
            vx = [p[0] for p in pts]
            med = [p[1]["median_us"] for p in pts]
            q1 = [p[1]["q1_us"] for p in pts]
            q3 = [p[1]["q3_us"] for p in pts]
            ms = 7.5 if marker == "s" else 5.5
            ax.plot(vx, med, label=label, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=ms,
                    markerfacecolor="white" if marker == "s" else color, zorder=4 if marker == "o" else 3)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(SIZES)
        ax.set_xticklabels([str(s) for s in SIZES])
        ax.set_xlabel("Polygon Vertex Count ($V$)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        if key == "star_concave":
            ax.text(0.04, 0.92, "Convex Binary: N/A (non-convex)", transform=ax.transAxes,
                    fontsize=8.5, color="#445", bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
        elif key == "far_field_75_out":
            ax.text(0.04, 0.92, "BBox precomputed ($O(V)$ once)", transform=ax.transAxes,
                    fontsize=8.5, color="#445", bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel(r"Median CPU Time per Query ($\mu$s, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Point-in-Polygon Algorithm Scaling Across Geometry & Query Regimes (CPU Median & IQR)", fontsize=12.5, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} (V={last['vertices']}, rej={last['bbox_reject_rate']}) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:24s}: {st['median_us']:8.3f} us (IQR {st['iqr_us']:.3f}, loops={st['loops']})")
