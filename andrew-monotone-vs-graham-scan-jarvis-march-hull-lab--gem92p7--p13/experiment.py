#!/usr/bin/env python3
"""Exploratory R&D (P13): 2D Convex Hull Algorithms (Andrew Monotone Chain vs Graham Scan vs Jarvis March vs Quickhull).
12-seed reproducible benchmark on Uniform Disk (small hull h) vs Circle Perimeter (h=N).
"""
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(9241, 9253))
T_CRIT = 2.201
EN_VERDICT = {"成立": "Confirmed", "有条件成立": "Conditionally Confirmed", "部分成立": "Partially Confirmed", "已否证": "Refuted"}
N_DISK = 1500
N_CIRCLE = 800


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def andrew_monotone(pts):
    pts = sorted(set(pts))
    if len(pts) <= 1:
        return pts
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def graham_scan(pts):
    pts = list(set(pts))
    if len(pts) <= 1:
        return pts
    p0 = min(pts, key=lambda p: (p[1], p[0]))
    rest = [p for p in pts if p != p0]
    rest.sort(key=lambda p: (math.atan2(p[1] - p0[1], p[0] - p0[0]), (p[0] - p0[0]) ** 2 + (p[1] - p0[1]) ** 2))
    hull = [p0]
    for p in rest:
        while len(hull) >= 2 and cross(hull[-2], hull[-1], p) <= 0:
            hull.pop()
        hull.append(p)
    return hull


def jarvis_march(pts):
    pts = list(set(pts))
    n = len(pts)
    if n <= 1:
        return pts
    start = min(range(n), key=lambda i: (pts[i][0], pts[i][1]))
    hull = []
    p = start
    while True:
        hull.append(pts[p])
        q = (p + 1) % n
        for r in range(n):
            c = cross(pts[p], pts[q], pts[r])
            if c < 0 or (c == 0 and ((pts[r][0]-pts[p][0])**2 + (pts[r][1]-pts[p][1])**2 > (pts[q][0]-pts[p][0])**2 + (pts[q][1]-pts[p][1])**2)):
                q = r
        p = q
        if p == start:
            break
    return hull


def quickhull(pts):
    pts = list(set(pts))
    if len(pts) <= 2:
        return pts
    a = min(pts, key=lambda p: (p[0], p[1]))
    b = max(pts, key=lambda p: (p[0], p[1]))

    def build(s, p1, p2):
        if not s:
            return []
        far = max(s, key=lambda p: cross(p1, p2, p))
        left1 = [p for p in s if cross(p1, far, p) > 0]
        left2 = [p for p in s if cross(far, p2, p) > 0]
        return build(left1, p1, far) + [far] + build(left2, far, p2)

    above = [p for p in pts if cross(a, b, p) > 0]
    below = [p for p in pts if cross(b, a, p) > 0]
    return [a] + build(above, a, b) + [b] + build(below, b, a)


def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(d.mean())
    var_d = float(d.var(ddof=1))
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e6, mean_d)
        sd_d = 0.0
    else:
        sd_d = math.sqrt(var_d)
        t_stat = mean_d / (sd_d / math.sqrt(len(d)))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": float(t_stat), "significant": bool(abs(t_stat) > T_CRIT)}


def run():
    algos = [
        ("Andrew Monotone", andrew_monotone),
        ("Graham Scan", graham_scan),
        ("Jarvis March", jarvis_march),
        ("Quickhull", quickhull),
    ]
    disk_t = {name: [] for name, _ in algos}
    circ_t = {name: [] for name, _ in algos}
    disk_h = []

    for seed in SEEDS:
        rng = random.Random(seed)
        pts_disk = []
        for _ in range(N_DISK):
            r = math.sqrt(rng.random())
            th = rng.uniform(0, 2 * math.pi)
            pts_disk.append((r * math.cos(th), r * math.sin(th)))
        ref_disk = set(andrew_monotone(pts_disk))
        disk_h.append(len(ref_disk))

        for name, fn in algos:
            t0 = time.perf_counter()
            h = fn(pts_disk)
            dt = (time.perf_counter() - t0) * 1000.0
            assert set(h) == ref_disk, f"Disk hull mismatch for {name}"
            disk_t[name].append(dt)

        pts_circ = []
        for i in range(N_CIRCLE):
            th = (2 * math.pi * i) / N_CIRCLE + rng.uniform(-1e-4, 1e-4)
            pts_circ.append((math.cos(th), math.sin(th)))
        rng.shuffle(pts_circ)
        ref_circ = set(andrew_monotone(pts_circ))
        assert len(ref_circ) == N_CIRCLE

        for name, fn in algos:
            t0 = time.perf_counter()
            h = fn(pts_circ)
            dt = (time.perf_counter() - t0) * 1000.0
            assert set(h) == ref_circ, f"Circle hull mismatch for {name}"
            circ_t[name].append(dt)

    summary = {
        "disk": {n: {"mean_ms": float(np.mean(disk_t[n])), "std_ms": float(np.std(disk_t[n], ddof=1))} for n, _ in algos},
        "circle": {n: {"mean_ms": float(np.mean(circ_t[n])), "std_ms": float(np.std(circ_t[n], ddof=1))} for n, _ in algos},
        "disk_mean_hull_size": float(np.mean(disk_h)),
    }
    tests = {
        "disk_andrew_vs_graham": paired_t(disk_t["Andrew Monotone"], disk_t["Graham Scan"]),
        "circ_andrew_vs_graham": paired_t(circ_t["Andrew Monotone"], circ_t["Graham Scan"]),
        "circ_andrew_vs_jarvis": paired_t(circ_t["Andrew Monotone"], circ_t["Jarvis March"]),
        "disk_andrew_vs_jarvis": paired_t(disk_t["Andrew Monotone"], disk_t["Jarvis March"]),
    }

    andrew_beats_graham_disk = tests["disk_andrew_vs_graham"]["significant"] and tests["disk_andrew_vs_graham"]["mean_diff"] < 0
    andrew_beats_jarvis_circ = tests["circ_andrew_vs_jarvis"]["significant"] and tests["circ_andrew_vs_jarvis"]["mean_diff"] < 0
    verdict = "成立" if (andrew_beats_graham_disk and andrew_beats_jarvis_circ) else "有条件成立"

    out = {
        "seeds": SEEDS, "n_disk": N_DISK, "n_circle": N_CIRCLE, "t_crit_df11": T_CRIT,
        "summary": summary, "paired_t_tests": tests, "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.5), dpi=140)
    names = [n for n, _ in algos]
    short = ["Andrew\nMonotone", "Graham\nScan", "Jarvis\nMarch", "Quickhull"]
    colors = ["#2563eb", "#f59e0b", "#ef4444", "#10b981"]

    for ax, key, title, logy in [
        (axes[0], "disk", f"Uniform Disk (N={N_DISK}, mean h={summary['disk_mean_hull_size']:.1f})", False),
        (axes[1], "circle", f"Circle Perimeter (N={N_CIRCLE}, h={N_CIRCLE}, Log Scale)", True),
    ]:
        means = [summary[key][n]["mean_ms"] for n in names]
        stds = [summary[key][n]["std_ms"] for n in names]
        ax.bar(short, means, yerr=stds, capsize=4, color=colors, edgecolor="#111827")
        if logy:
            ax.set_yscale("log")
            ax.set_ylim(min(means) * 0.4, max(v + e for v, e in zip(means, stds)) * 2.6)
            for i, v in enumerate(means):
                ax.text(i, (v + stds[i]) * 1.18, f"{v:.2f} ms", ha="center", va="bottom", fontsize=8.3)
        else:
            ax.set_ylim(0, max(v + e for v, e in zip(means, stds)) * 1.24)
            for i, v in enumerate(means):
                ax.text(i, v + stds[i] + max(means)*0.03, f"{v:.2f} ms", ha="center", va="bottom", fontsize=8.3)
        ax.set_title(title, fontsize=10.5, pad=8)
        ax.set_ylabel("Wall Time (ms)")
        ax.grid(axis="y", alpha=0.3)

    fig.suptitle(f"P13: 2D Convex Hull Baselines Across Output-Sensitive Regimes (12 Seeds, Verdict: {EN_VERDICT[verdict]})", fontsize=11.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict}, Disk Andrew={summary['disk']['Andrew Monotone']['mean_ms']:.2f}ms Graham={summary['disk']['Graham Scan']['mean_ms']:.2f}ms Jarvis={summary['disk']['Jarvis March']['mean_ms']:.2f}ms | Circle Andrew={summary['circle']['Andrew Monotone']['mean_ms']:.2f}ms Jarvis={summary['circle']['Jarvis March']['mean_ms']:.2f}ms")


if __name__ == "__main__":
    run()
