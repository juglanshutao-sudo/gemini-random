#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): 2D Convex Hull Algorithms —
Andrew's Monotone Chain vs Graham Scan vs Jarvis March vs Quickhull.

Preregistered Hypotheses:
- H1 (Uniform Disk N=1,200, 12 seeds): Jarvis March requires >= 4.0× more orientation
  tests than Andrew's Monotone Chain, while Quickhull uses <= 80% of Andrew's orientation tests.
- H2 (All-On-Circle Worst Case N=400, h=N, 12 seeds): Jarvis March degenerates to >= 150×
  more orientation tests than Andrew's Monotone Chain, while Andrew stays <= 3.0×N orientation tests.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def andrew_monotone_chain(pts: list[tuple[float, float]]) -> tuple[list[tuple[float, float]], int]:
    sp = sorted(set(pts))
    if len(sp) <= 2:
        return sp, 0
    ops = 0
    lower: list[tuple[float, float]] = []
    for p in sp:
        while len(lower) >= 2:
            ops += 1
            if _cross(lower[-2], lower[-1], p) <= 0:
                lower.pop()
            else:
                break
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(sp):
        while len(upper) >= 2:
            ops += 1
            if _cross(upper[-2], upper[-1], p) <= 0:
                upper.pop()
            else:
                break
        upper.append(p)
    return lower[:-1] + upper[:-1], ops


def graham_scan(pts: list[tuple[float, float]]) -> tuple[list[tuple[float, float]], int]:
    uniq = list(set(pts))
    if len(uniq) <= 2:
        return sorted(uniq), 0
    pivot = min(uniq, key=lambda p: (p[1], p[0]))
    rest = [p for p in uniq if p != pivot]
    rest.sort(key=lambda p: (math.atan2(p[1] - pivot[1], p[0] - pivot[0]), (p[0] - pivot[0]) ** 2 + (p[1] - pivot[1]) ** 2))
    ops = 0
    stack = [pivot]
    for p in rest:
        while len(stack) >= 2:
            ops += 1
            if _cross(stack[-2], stack[-1], p) <= 0:
                stack.pop()
            else:
                break
        stack.append(p)
    return stack, ops


def jarvis_march(pts: list[tuple[float, float]]) -> tuple[list[tuple[float, float]], int]:
    uniq = list(set(pts))
    n = len(uniq)
    if n <= 2:
        return sorted(uniq), 0
    start = min(range(n), key=lambda i: (uniq[i][0], uniq[i][1]))
    hull = []
    cur = start
    ops = 0
    while True:
        hull.append(uniq[cur])
        nxt = (cur + 1) % n
        for i in range(n):
            if i == cur or i == nxt:
                continue
            ops += 1
            c = _cross(uniq[cur], uniq[nxt], uniq[i])
            if c < 0 or (c == 0 and (uniq[i][0] - uniq[cur][0]) ** 2 + (uniq[i][1] - uniq[cur][1]) ** 2 > (uniq[nxt][0] - uniq[cur][0]) ** 2 + (uniq[nxt][1] - uniq[cur][1]) ** 2):
                nxt = i
        cur = nxt
        if cur == start:
            break
    return hull, ops


def quickhull(pts: list[tuple[float, float]]) -> tuple[list[tuple[float, float]], int]:
    uniq = list(set(pts))
    if len(uniq) <= 2:
        return sorted(uniq), 0
    ops = 0
    pmin = min(uniq, key=lambda p: (p[0], p[1]))
    pmax = max(uniq, key=lambda p: (p[0], p[1]))
    hull_pts = {pmin, pmax}

    def recurse(a: tuple[float, float], b: tuple[float, float], subset: list[tuple[float, float]]) -> None:
        nonlocal ops
        if not subset:
            return
        far = None
        max_c = 0.0
        for p in subset:
            ops += 1
            c = _cross(a, b, p)
            if c > max_c:
                max_c = c
                far = p
        if far is None:
            return
        hull_pts.add(far)
        left_af = []
        left_fb = []
        for p in subset:
            if p == far:
                continue
            ops += 1
            if _cross(a, far, p) > 0:
                left_af.append(p)
            else:
                ops += 1
                if _cross(far, b, p) > 0:
                    left_fb.append(p)
        recurse(a, far, left_af)
        recurse(far, b, left_fb)

    above, below = [], []
    for p in uniq:
        if p == pmin or p == pmax:
            continue
        ops += 1
        c = _cross(pmin, pmax, p)
        if c > 0:
            above.append(p)
        elif c < 0:
            below.append(p)
    recurse(pmin, pmax, above)
    recurse(pmax, pmin, below)
    h = list(hull_pts)
    if len(h) > 2:
        cx = sum(p[0] for p in h) / len(h)
        cy = sum(p[1] for p in h) / len(h)
        h.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    return h, ops


def run_experiment(n_seeds: int = 12) -> dict:
    algos = [("Andrew", andrew_monotone_chain), ("Graham", graham_scan), ("Jarvis", jarvis_march), ("Quickhull", quickhull)]
    regimes = ["uniform_disk", "gaussian_2d", "circle_worst"]
    ops_rec = {r: {a: [] for a, _ in algos} for r in regimes}
    hull_sizes = {r: [] for r in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(171100 + seed)
        # 1. Uniform Disk N=1200
        rad = np.sqrt(rng.uniform(0.0, 1.0, 1200))
        th = rng.uniform(0.0, 2.0 * math.pi, 1200)
        p_disk = list(zip((rad * np.cos(th)).tolist(), (rad * np.sin(th)).tolist()))
        # 2. Gaussian 2D N=1200
        gx, gy = rng.normal(0.0, 1.0, 1200), rng.normal(0.0, 1.0, 1200)
        p_gauss = list(zip(gx.tolist(), gy.tolist()))
        # 3. All-on-circle worst case N=400
        tc = rng.uniform(0.0, 2.0 * math.pi, 400)
        p_circ = list(zip(np.cos(tc).tolist(), np.sin(tc).tolist()))

        for rname, pts in [("uniform_disk", p_disk), ("gaussian_2d", p_gauss), ("circle_worst", p_circ)]:
            ref_set = None
            for aname, fn in algos:
                h, ops = fn(pts)
                hs = set(h)
                if ref_set is None:
                    ref_set = hs
                    hull_sizes[rname].append(len(hs))
                else:
                    assert hs == ref_set, f"Hull mismatch in {rname} for {aname}: {len(hs)} vs {len(ref_set)}"
                ops_rec[rname][aname].append(ops)

    summary: dict = {"config": {"n_seeds": n_seeds, "N_disk": 1200, "N_gauss": 1200, "N_circle": 400}, "regimes": {}}
    for r in regimes:
        summary["regimes"][r] = {
            "mean_hull_size": round(float(np.mean(hull_sizes[r])), 2),
            "algorithms": {
                a: {
                    "mean_orient_tests": round(float(np.mean(ops_rec[r][a])), 1),
                    "std_orient_tests": round(float(np.std(ops_rec[r][a], ddof=1)), 1),
                }
                for a, _ in algos
            },
        }
    dk = summary["regimes"]["uniform_disk"]["algorithms"]
    cc = summary["regimes"]["circle_worst"]["algorithms"]
    summary["derived"] = {
        "h1_disk_jarvis_vs_andrew_x": round(dk["Jarvis"]["mean_orient_tests"] / dk["Andrew"]["mean_orient_tests"], 2),
        "h1_disk_quickhull_vs_andrew_pct": round((dk["Quickhull"]["mean_orient_tests"] / dk["Andrew"]["mean_orient_tests"]) * 100.0, 2),
        "h2_circle_jarvis_vs_andrew_x": round(cc["Jarvis"]["mean_orient_tests"] / cc["Andrew"]["mean_orient_tests"], 2),
        "h2_circle_andrew_per_N": round(cc["Andrew"]["mean_orient_tests"] / 400.0, 3),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    algos = [("Andrew", "#2563eb", "Andrew\nChain"), ("Graham", "#0ea5e9", "Graham\nScan"), ("Quickhull", "#16a34a", "Quickhull"), ("Jarvis", "#dc2626", "Jarvis\nMarch")]
    x = np.arange(len(algos))
    w = 0.36
    y_d = [summary["regimes"]["uniform_disk"]["algorithms"][a]["mean_orient_tests"] for a, _, _ in algos]
    y_g = [summary["regimes"]["gaussian_2d"]["algorithms"][a]["mean_orient_tests"] for a, _, _ in algos]
    b1 = ax1.bar(x - w / 2, y_d, w, label="Uniform Disk (N=1200)", color="#2563eb")
    b2 = ax1.bar(x + w / 2, y_g, w, label="2D Gaussian (N=1200)", color="#16a34a")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + max(y_d) * 0.02, f"{int(round(h)):,}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([l for _, _, l in algos])
    ax1.set_ylim(0, max(y_d) * 1.2)
    ax1.set_ylabel("Orientation Tests (Cross Products)")
    ax1.set_title("Interior-Heavy Point Clouds (N = 1,200)", fontsize=10.2, fontweight="bold")
    ax1.legend(fontsize=8.5)
    ax1.grid(True, axis="y", alpha=0.25)

    y_c = [summary["regimes"]["circle_worst"]["algorithms"][a]["mean_orient_tests"] for a, _, _ in algos]
    bc = ax2.bar([l for _, _, l in algos], y_c, color=[c for _, c, _ in algos])
    ax2.set_yscale("log")
    for b, v in zip(bc, y_c):
        ax2.text(b.get_x() + b.get_width() / 2, v * 1.35, f"{int(round(v)):,}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax2.set_ylim(min(y_c) * 0.3, max(y_c) * 5.0)
    ax2.set_ylabel("Orientation Tests (log scale)")
    ax2.set_title("All-On-Circle Worst Case (N = 400, h = 400)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("2D Convex Hull Orientation Complexity Across Geometries (12 Seeds)", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(42)
    pts = list(zip(rng.uniform(-10, 10, 150).tolist(), rng.uniform(-10, 10, 150).tolist()))
    h1, _ = andrew_monotone_chain(pts)
    h2, _ = graham_scan(pts)
    h3, _ = jarvis_march(pts)
    h4, _ = quickhull(pts)
    assert set(h1) == set(h2) == set(h3) == set(h4)
    print(f"convex_hull_lab self-test: PASS (all 4 convex hull algorithms agree on {len(h1)} hull vertices)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
