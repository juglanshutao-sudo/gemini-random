#!/usr/bin/env python3
"""Exploratory R&D (P12): Welzl MEC vs Ritter, Centroid-Max, and Bounding-Box Enclosing Circles."""
import json
import math
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(6101, 6113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
EPS = 1e-9


def dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def circle_two(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float, float]:
    cx = 0.5 * (a[0] + b[0])
    cy = 0.5 * (a[1] + b[1])
    return cx, cy, 0.5 * dist(a, b)


def circle_three(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> tuple[float, float, float]:
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        # Collinear fallback: largest pair circle
        pairs = [circle_two(a, b), circle_two(b, c), circle_two(a, c)]
        return max(pairs, key=lambda t: t[2])
    a2 = ax * ax + ay * ay
    b2 = bx * bx + by * by
    c2 = cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    return ux, uy, math.hypot(ux - ax, uy - ay)


def in_circle(c: tuple[float, float, float], p: tuple[float, float]) -> bool:
    return math.hypot(p[0] - c[0], p[1] - c[1]) <= c[2] + 1e-9


def welzl_iterative(pts: list[tuple[float, float]], rng: random.Random) -> tuple[float, float, float]:
    """Iterative randomized incremental MEC (exact Welzl optimum, avoids recursion limit)."""
    if not pts:
        raise ValueError("pts must be non-empty")
    arr = list(pts)
    rng.shuffle(arr)
    c = (arr[0][0], arr[0][1], 0.0)
    for i in range(1, len(arr)):
        p = arr[i]
        if not in_circle(c, p):
            c = (p[0], p[1], 0.0)
            for j in range(i):
                q = arr[j]
                if not in_circle(c, q):
                    c = circle_two(p, q)
                    for k in range(j):
                        r = arr[k]
                        if not in_circle(c, r):
                            c = circle_three(p, q, r)
    return c


def ritter_circle(pts: list[tuple[float, float]]) -> tuple[float, float, float]:
    if not pts:
        raise ValueError("pts must be non-empty")
    p0 = pts[0]
    p1 = max(pts, key=lambda p: dist(p0, p))
    p2 = max(pts, key=lambda p: dist(p1, p))
    cx, cy, r = circle_two(p1, p2)
    for p in pts:
        d = math.hypot(p[0] - cx, p[1] - cy)
        if d > r:
            new_r = 0.5 * (r + d)
            k = (new_r - r) / d
            cx += (p[0] - cx) * k
            cy += (p[1] - cy) * k
            r = new_r
    return cx, cy, r


def centroid_circle(pts: list[tuple[float, float]]) -> tuple[float, float, float]:
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    r = max(math.hypot(p[0] - cx, p[1] - cy) for p in pts)
    return cx, cy, r


def bbox_circle(pts: list[tuple[float, float]]) -> tuple[float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    r = max(math.hypot(p[0] - cx, p[1] - cy) for p in pts)
    return cx, cy, r


def generate_points(regime: str, rng: random.Random, n: int = 350) -> list[tuple[float, float]]:
    if regime == "uniform_square":
        return [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(n)]
    elif regime == "anisotropic_gaussian":
        ang = rng.uniform(0, math.pi)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for _ in range(n):
            u = rng.gauss(0, 6.0)
            v = rng.gauss(0, 1.8)
            pts.append((u * ca - v * sa, u * sa + v * ca))
        return pts
    elif regime == "triangle_ring_outliers":
        # 3 sharp clusters forming an obtuse/acute triangle + interior noise
        verts = [(0.0, 10.0), (-9.0, -5.0), (9.5, -4.5)]
        pts = []
        for i in range(n):
            vx, vy = verts[i % 3]
            pts.append((vx + rng.gauss(0, 1.1), vy + rng.gauss(0, 1.1)))
        return pts
    raise ValueError(regime)


def paired_t_df11(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": None, "deterministic": True, "significant_p05": abs(mean_d) > 1e-12}
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat, "deterministic": False, "significant_p05": abs(t_stat) > T_CRIT_DF11}


def main() -> None:
    regimes = ["uniform_square", "anisotropic_gaussian", "triangle_ring_outliers"]
    methods = ["welzl", "ritter", "centroid", "bbox"]
    per_regime = {}

    for reg in regimes:
        areas = {m: [] for m in methods}
        times_ms = {m: [] for m in methods}
        for seed in SEEDS:
            rng = random.Random(seed)
            pts = generate_points(reg, rng, n=350)
            for m in methods:
                t0 = time.perf_counter()
                if m == "welzl":
                    c = welzl_iterative(pts, random.Random(seed + 999))
                elif m == "ritter":
                    c = ritter_circle(pts)
                elif m == "centroid":
                    c = centroid_circle(pts)
                else:
                    c = bbox_circle(pts)
                dt = (time.perf_counter() - t0) * 1000.0
                # Verify 100% point containment
                assert all(in_circle(c, p) for p in pts), f"Containment failure in {m}"
                areas[m].append(math.pi * c[2] * c[2])
                times_ms[m].append(dt)

        summary = {
            m: {
                "mean_area": float(np.mean(areas[m])),
                "sd_area": float(np.std(areas[m], ddof=1)),
                "mean_ms": float(np.mean(times_ms[m])),
                "area_ratio_vs_welzl": float(np.mean([a / w for a, w in zip(areas[m], areas["welzl"])])),
            }
            for m in methods
        }
        tests = {f"welzl_minus_{b}": paired_t_df11(areas["welzl"], areas[b]) for b in ["ritter", "centroid", "bbox"]}
        wins_all = all(tests[f"welzl_minus_{b}"]["mean_diff"] < 0 and tests[f"welzl_minus_{b}"]["significant_p05"] for b in ["ritter", "centroid", "bbox"])
        per_regime[reg] = {"summary": summary, "paired_tests": tests, "welzl_wins_all_baselines": wins_all}

    wins = sum(1 for r in regimes if per_regime[r]["welzl_wins_all_baselines"])
    verdict = "成立" if wins == len(regimes) else ("有条件成立" if wins >= 1 else "已否证")

    out_dir = Path(__file__).resolve().parent
    results = {
        "project": "welzl-vs-ritter-bbox-enclosing-circle-lab--gem61g4--p12",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT_DF11,
        "hypothesis": "Welzl randomized incremental MEC achieves strictly smaller enclosing disk area than Ritter, Centroid-Max, and Bounding-Box baselines across all three 2D point distributions with 100% containment.",
        "verdict": verdict,
        "regimes_won_by_welzl": wins,
        "per_regime": per_regime,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Plot area overhead ratio relative to Welzl (1.00 = optimal)
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
    x = np.arange(len(regimes))
    width = 0.19
    labels_pretty = ["Uniform Square\n(N=350)", "Anisotropic Gaussian\n(N=350)", "Triangle Ring\nClusters (N=350)"]
    colors = ["#2563eb", "#16a34a", "#f59e0b", "#dc2626"]
    names = ["Welzl MEC (Opt)", "Ritter Heuristic", "Centroid-Max", "BBox-Center"]

    for idx, (m, name, col) in enumerate(zip(methods, names, colors)):
        ratios = [per_regime[r]["summary"][m]["area_ratio_vs_welzl"] for r in regimes]
        bars = ax.bar(x + (idx - 1.5) * width, ratios, width, label=name, color=col, alpha=0.9)
        for bar, val in zip(bars, ratios):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.015, f"{val:.3f}x", ha="center", va="bottom", fontsize=7.5)

    ax.axhline(1.0, color="#1e293b", linestyle=":", linewidth=1.0)
    ax.set_ylabel("Mean Enclosing Area Ratio vs Welzl (1.000x = optimal)")
    ax.set_title(f"2D Minimum Enclosing Circle Area Ratio (12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels_pretty)
    max_r = max(per_regime[r]["summary"][m]["area_ratio_vs_welzl"] for r in regimes for m in methods)
    ax.set_ylim(0.85, max_r * 1.15)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P12 DONE: verdict={verdict}, wins={wins}/3")
    for r in regimes:
        s = per_regime[r]["summary"]
        print(f"  {r}: welzl={s['welzl']['mean_area']:.2f}, ritter={s['ritter']['area_ratio_vs_welzl']:.3f}x, centroid={s['centroid']['area_ratio_vs_welzl']:.3f}x, bbox={s['bbox']['area_ratio_vs_welzl']:.3f}x")


if __name__ == "__main__":
    main()
