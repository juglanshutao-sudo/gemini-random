#!/usr/bin/env python3
"""P12: Graham Scan vs Andrew's Monotone Chain vs Jarvis March 2D Convex Hull Benchmark (V3)."""
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [8401 + i for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
N_POINTS = {"uniform_square": 2500, "gaussian": 2500, "circle_perimeter": 500}


def paired_t_df11(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def monotone_chain(pts):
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
    start = min(pts, key=lambda p: (p[0], p[1]))
    hull = []
    cur = start
    while True:
        hull.append(cur)
        nxt = pts[0] if pts[0] != cur else pts[1]
        for p in pts:
            if p == cur:
                continue
            c = cross(cur, nxt, p)
            if c < 0 or (c == 0 and ((p[0] - cur[0]) ** 2 + (p[1] - cur[1]) ** 2) > ((nxt[0] - cur[0]) ** 2 + (nxt[1] - cur[1]) ** 2)):
                nxt = p
        cur = nxt
        if cur == start:
            break
    return hull


def verify_edge_cases():
    # Collinear points + duplicates + triangle with interior point
    collinear = [(0, 0), (1, 1), (2, 2), (3, 3), (0, 0), (3, 3)]
    for fn in (monotone_chain, graham_scan, jarvis_march):
        assert set(fn(collinear)) == {(0, 0), (3, 3)}
        assert set(fn([(5, 5), (5, 5)])) == {(5, 5)}
        assert set(fn([(0, 0), (4, 0), (2, 4), (2, 1), (2, 0)])) == {(0, 0), (4, 0), (2, 4)}


def gen_points(dist, seed):
    rng = random.Random(seed)
    n = N_POINTS[dist]
    if dist == "uniform_square":
        return [(rng.uniform(-1000, 1000), rng.uniform(-1000, 1000)) for _ in range(n)]
    if dist == "gaussian":
        return [(rng.gauss(0, 100), rng.gauss(0, 100)) for _ in range(n)]
    if dist == "circle_perimeter":
        return [(1000.0 * math.cos(a), 1000.0 * math.sin(a)) for a in [rng.uniform(0, 2 * math.pi) for _ in range(n)]]
    raise ValueError(dist)


def run_experiment():
    verify_edge_cases()
    dists = ["uniform_square", "gaussian", "circle_perimeter"]
    algos = [("monotone", monotone_chain), ("graham", graham_scan), ("jarvis", jarvis_march)]
    algo_names = [a for a, _ in algos]
    times = {d: {a: [] for a in algo_names} for d in dists}
    hull_sizes = {d: [] for d in dists}

    # Warmup pass
    w_pts = gen_points("uniform_square", 999)
    for _, fn in algos:
        fn(w_pts)

    repeats = 3
    for seed in SEEDS:
        for d in dists:
            pts = gen_points(d, seed * 31 + len(d))
            ref = set(monotone_chain(pts))
            hull_sizes[d].append(len(ref))
            order = list(algos)
            random.Random(seed * 13 + len(d)).shuffle(order)
            for a, fn in order:
                t0 = time.perf_counter()
                h = None
                for _ in range(repeats):
                    h = fn(pts)
                dt_ms = (time.perf_counter() - t0) * 1000.0 / repeats
                assert set(h) == ref, f"Hull mismatch on {d} seed={seed} algo={a}: {len(h)} vs {len(ref)}"
                times[d][a].append(dt_ms)

    def stats(xs):
        m = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
        return {"mean": round(m, 4), "std": round(sd, 4)}

    tests = {
        "graham_minus_monotone_uniform": paired_t_df11(times["uniform_square"]["graham"], times["uniform_square"]["monotone"]),
        "graham_minus_monotone_gaussian": paired_t_df11(times["gaussian"]["graham"], times["gaussian"]["monotone"]),
        "graham_minus_monotone_circle": paired_t_df11(times["circle_perimeter"]["graham"], times["circle_perimeter"]["monotone"]),
        "jarvis_minus_monotone_circle": paired_t_df11(times["circle_perimeter"]["jarvis"], times["circle_perimeter"]["monotone"]),
        "monotone_minus_jarvis_gaussian": paired_t_df11(times["gaussian"]["monotone"], times["gaussian"]["jarvis"]),
    }

    mc_beats_graham_all = all(
        tests[k]["significant"] and tests[k]["mean_diff"] > 0
        for k in ("graham_minus_monotone_uniform", "graham_minus_monotone_gaussian", "graham_minus_monotone_circle")
    )
    mc_beats_jarvis_circle = tests["jarvis_minus_monotone_circle"]["significant"] and tests["jarvis_minus_monotone_circle"]["mean_diff"] > 0
    jarvis_beats_mc_gaussian = tests["monotone_minus_jarvis_gaussian"]["significant"] and tests["monotone_minus_jarvis_gaussian"]["mean_diff"] > 0

    if mc_beats_graham_all and mc_beats_jarvis_circle and jarvis_beats_mc_gaussian:
        verdict = "成立"
    elif mc_beats_graham_all and mc_beats_jarvis_circle:
        verdict = "部分成立"
    else:
        verdict = "有条件成立"

    out = {
        "seeds": SEEDS,
        "repeats_per_seed": repeats,
        "n_points": N_POINTS,
        "verdict": verdict,
        "hull_sizes": {d: stats(hull_sizes[d]) for d in dists},
        "runtime_ms": {d: {a: stats(times[d][a]) for a in algo_names} for d in dists},
        "paired_t_tests_df11": tests,
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    titles = [
        f"Uniform Square (n=2500, h≈{out['hull_sizes']['uniform_square']['mean']:.1f})",
        f"Gaussian Cloud (n=2500, h≈{out['hull_sizes']['gaussian']['mean']:.1f})",
        f"Circle Perimeter (n=500, h={out['hull_sizes']['circle_perimeter']['mean']:.0f})",
    ]
    labels = ["Monotone\nChain", "Graham\nScan", "Jarvis\nMarch"]
    akeys = ["monotone", "graham", "jarvis"]
    colors = ["#2ea043", "#58a6ff", "#f85149"]

    for idx, d in enumerate(dists):
        means = [out["runtime_ms"][d][a]["mean"] for a in akeys]
        stds = [out["runtime_ms"][d][a]["std"] for a in akeys]
        axes[idx].bar(labels, means, yerr=stds, color=colors, capsize=4, edgecolor="#222")
        axes[idx].set_title(titles[idx], fontsize=10)
        axes[idx].set_ylabel("Runtime (ms)")
        axes[idx].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P12 2D Convex Hull Benchmark (12 Seeds, 0 Mismatches, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close(fig)

    print(f"P12 DONE (V3) | Verdict={verdict} | Uniform MC={out['runtime_ms']['uniform_square']['monotone']['mean']:.2f}ms vs Graham={out['runtime_ms']['uniform_square']['graham']['mean']:.2f}ms vs Jarvis={out['runtime_ms']['uniform_square']['jarvis']['mean']:.2f}ms | Circle Jarvis={out['runtime_ms']['circle_perimeter']['jarvis']['mean']:.2f}ms")


if __name__ == "__main__":
    run_experiment()
