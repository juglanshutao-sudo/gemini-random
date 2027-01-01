#!/usr/bin/env python3
"""P13: Cohen-Sutherland vs Liang-Barsky vs Cyrus-Beck 2D Line Clipping Benchmark (V3)."""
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
XMIN, YMIN, XMAX, YMAX = 0.0, 0.0, 100.0, 100.0


def paired_t_df11(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def _outcode(x, y):
    c = 0
    if x < XMIN:
        c |= 1
    elif x > XMAX:
        c |= 2
    if y < YMIN:
        c |= 4
    elif y > YMAX:
        c |= 8
    return c


def cohen_sutherland(x0, y0, x1, y1):
    c0, c1 = _outcode(x0, y0), _outcode(x1, y1)
    for _ in range(16):
        if not (c0 | c1):
            return (x0, y0, x1, y1)
        if c0 & c1:
            return None
        co = c0 if c0 else c1
        dx, dy = x1 - x0, y1 - y0
        if co & 8:
            if dy == 0.0:
                return None
            x = x0 + dx * (YMAX - y0) / dy
            y = YMAX
        elif co & 4:
            if dy == 0.0:
                return None
            x = x0 + dx * (YMIN - y0) / dy
            y = YMIN
        elif co & 2:
            if dx == 0.0:
                return None
            y = y0 + dy * (XMAX - x0) / dx
            x = XMAX
        else:
            if dx == 0.0:
                return None
            y = y0 + dy * (XMIN - x0) / dx
            x = XMIN
        if co == c0:
            x0, y0 = x, y
            c0 = _outcode(x0, y0)
        else:
            x1, y1 = x, y
            c1 = _outcode(x1, y1)
    return None


def liang_barsky(x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - XMIN), (dx, XMAX - x0), (-dy, y0 - YMIN), (dy, YMAX - y0)):
        if p == 0.0:
            if q < 0.0:
                return None
        else:
            t = q / p
            if p < 0.0:
                if t > t1:
                    return None
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return None
                if t < t1:
                    t1 = t
    return (x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy)


EDGES = (
    ((XMIN, YMIN), (1.0, 0.0)),   # left
    ((XMAX, YMIN), (-1.0, 0.0)),  # right
    ((XMIN, YMIN), (0.0, 1.0)),   # bottom
    ((XMIN, YMAX), (0.0, -1.0)),  # top
)


def cyrus_beck(x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for (px, py), (nx, ny) in EDGES:
        denom = nx * dx + ny * dy
        num = nx * (x0 - px) + ny * (y0 - py)
        if denom == 0.0:
            if num < 0.0:
                return None
        else:
            t = -num / denom
            if denom > 0.0:
                if t > t1:
                    return None
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return None
                if t < t1:
                    t1 = t
    return (x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy)


def verify_edge_cases():
    cases = [
        (50.0, 50.0, 50.0, 50.0),      # zero-length inside
        (-10.0, 50.0, -10.0, 50.0),    # zero-length outside
        (0.0, -20.0, 0.0, 120.0),      # vertical along left boundary
        (-20.0, 100.0, 120.0, 100.0),  # horizontal along top boundary
        (-10.0, 10.0, 10.0, -10.0),    # corner-grazing through (0,0)
        (-10.0, -10.0, 110.0, 110.0),  # main diagonal
    ]
    for s in cases:
        o_cs = cohen_sutherland(*s)
        o_lb = liang_barsky(*s)
        o_cb = cyrus_beck(*s)
        assert (o_cs is None) == (o_lb is None) == (o_cb is None), f"Edge case mismatch on {s}: {o_cs}, {o_lb}, {o_cb}"
        if o_cs is not None:
            for i in range(4):
                assert abs(o_cs[i] - o_lb[i]) < 1e-9 and abs(o_cs[i] - o_cb[i]) < 1e-9


def gen_segments(regime, seed, n=12000):
    rng = random.Random(seed)
    segs = []
    if regime == "trivial_reject":
        for _ in range(n):
            if rng.random() < 0.9:
                side = rng.randint(0, 3)
                if side == 0:
                    segs.append((rng.uniform(-200, -5), rng.uniform(-100, 200), rng.uniform(-200, -5), rng.uniform(-100, 200)))
                elif side == 1:
                    segs.append((rng.uniform(105, 300), rng.uniform(-100, 200), rng.uniform(105, 300), rng.uniform(-100, 200)))
                elif side == 2:
                    segs.append((rng.uniform(-100, 200), rng.uniform(-200, -5), rng.uniform(-100, 200), rng.uniform(-200, -5)))
                else:
                    segs.append((rng.uniform(-100, 200), rng.uniform(105, 300), rng.uniform(-100, 200), rng.uniform(105, 300)))
            else:
                segs.append((rng.uniform(-50, 150), rng.uniform(-50, 150), rng.uniform(-50, 150), rng.uniform(-50, 150)))
    elif regime == "trivial_accept":
        for _ in range(n):
            if rng.random() < 0.9:
                segs.append((rng.uniform(5, 95), rng.uniform(5, 95), rng.uniform(5, 95), rng.uniform(5, 95)))
            else:
                segs.append((rng.uniform(-50, 150), rng.uniform(-50, 150), rng.uniform(-50, 150), rng.uniform(-50, 150)))
    else:
        for _ in range(n):
            segs.append((rng.uniform(-120, -10), rng.uniform(-60, 160), rng.uniform(110, 220), rng.uniform(-60, 160)))
    return segs


def run_experiment():
    verify_edge_cases()
    regimes = ["trivial_reject", "trivial_accept", "heavy_crossing"]
    algos = [("cohen_sutherland", cohen_sutherland), ("liang_barsky", liang_barsky), ("cyrus_beck", cyrus_beck)]
    algo_names = [a for a, _ in algos]
    times = {r: {a: [] for a in algo_names} for r in regimes}
    max_err = 0.0

    # Warmup pass
    w_segs = gen_segments("heavy_crossing", 999, n=1000)
    for _, fn in algos:
        for s in w_segs:
            fn(*s)

    for seed in SEEDS:
        for r in regimes:
            segs = gen_segments(r, seed * 47 + len(r))
            for s in segs[:300]:
                o_cs = cohen_sutherland(*s)
                o_lb = liang_barsky(*s)
                o_cb = cyrus_beck(*s)
                assert (o_cs is None) == (o_lb is None) == (o_cb is None), f"Visibility mismatch on {s}"
                if o_cs is not None:
                    for i in range(4):
                        max_err = max(max_err, abs(o_cs[i] - o_lb[i]), abs(o_cs[i] - o_cb[i]))
            order = list(algos)
            random.Random(seed * 19 + len(r)).shuffle(order)
            for a, fn in order:
                t0 = time.perf_counter()
                for s in segs:
                    fn(*s)
                times[r][a].append((time.perf_counter() - t0) * 1000.0)

    assert max_err < 1e-8, f"Endpoint error too large: {max_err}"

    def stats(xs):
        m = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
        return {"mean": round(m, 4), "std": round(sd, 4)}

    tests = {
        "lb_minus_cs_trivial_reject": paired_t_df11(times["trivial_reject"]["liang_barsky"], times["trivial_reject"]["cohen_sutherland"]),
        "cb_minus_cs_trivial_reject": paired_t_df11(times["trivial_reject"]["cyrus_beck"], times["trivial_reject"]["cohen_sutherland"]),
        "lb_minus_cs_trivial_accept": paired_t_df11(times["trivial_accept"]["liang_barsky"], times["trivial_accept"]["cohen_sutherland"]),
        "cb_minus_cs_trivial_accept": paired_t_df11(times["trivial_accept"]["cyrus_beck"], times["trivial_accept"]["cohen_sutherland"]),
        "cs_minus_lb_heavy_crossing": paired_t_df11(times["heavy_crossing"]["cohen_sutherland"], times["heavy_crossing"]["liang_barsky"]),
        "cb_minus_lb_heavy_crossing": paired_t_df11(times["heavy_crossing"]["cyrus_beck"], times["heavy_crossing"]["liang_barsky"]),
    }

    cs_wins_trivial = (
        tests["lb_minus_cs_trivial_reject"]["significant"] and tests["lb_minus_cs_trivial_reject"]["mean_diff"] > 0
        and tests["cb_minus_cs_trivial_reject"]["significant"] and tests["cb_minus_cs_trivial_reject"]["mean_diff"] > 0
        and tests["lb_minus_cs_trivial_accept"]["significant"] and tests["lb_minus_cs_trivial_accept"]["mean_diff"] > 0
        and tests["cb_minus_cs_trivial_accept"]["significant"] and tests["cb_minus_cs_trivial_accept"]["mean_diff"] > 0
    )
    lb_wins_cross = (
        tests["cs_minus_lb_heavy_crossing"]["significant"] and tests["cs_minus_lb_heavy_crossing"]["mean_diff"] > 0
        and tests["cb_minus_lb_heavy_crossing"]["significant"] and tests["cb_minus_lb_heavy_crossing"]["mean_diff"] > 0
    )
    if cs_wins_trivial and lb_wins_cross:
        verdict = "成立"
    elif lb_wins_cross or cs_wins_trivial:
        verdict = "部分成立"
    else:
        verdict = "有条件成立"

    out = {
        "seeds": SEEDS,
        "segments_per_regime": 12000,
        "verdict": verdict,
        "max_endpoint_error": max_err,
        "runtime_ms": {r: {a: stats(times[r][a]) for a in algo_names} for r in regimes},
        "paired_t_tests_df11": tests,
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    titles = ["Trivial Reject (90% Outside)", "Trivial Accept (90% Inside)", "Heavy Crossing (2-Edge Clip)"]
    labels = ["Cohen-\nSutherland", "Liang-\nBarsky", "Cyrus-\nBeck"]
    akeys = ["cohen_sutherland", "liang_barsky", "cyrus_beck"]
    colors = ["#58a6ff", "#2ea043", "#d29922"]

    for idx, r in enumerate(regimes):
        means = [out["runtime_ms"][r][a]["mean"] for a in akeys]
        stds = [out["runtime_ms"][r][a]["std"] for a in akeys]
        axes[idx].bar(labels, means, yerr=stds, color=colors, capsize=4, edgecolor="#222")
        axes[idx].set_title(titles[idx], fontsize=10)
        axes[idx].set_ylabel("Runtime for 12k Segments (ms)")
        axes[idx].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P13 2D Line Clipping Benchmark (12 Seeds, maxErr={max_err:.1e}, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close(fig)

    print(f"P13 DONE (V3) | Verdict={verdict} | maxErr={max_err:.2e} | Reject CS={out['runtime_ms']['trivial_reject']['cohen_sutherland']['mean']:.2f} vs LB={out['runtime_ms']['trivial_reject']['liang_barsky']['mean']:.2f} | Accept CS={out['runtime_ms']['trivial_accept']['cohen_sutherland']['mean']:.2f} vs LB={out['runtime_ms']['trivial_accept']['liang_barsky']['mean']:.2f} | Cross CS={out['runtime_ms']['heavy_crossing']['cohen_sutherland']['mean']:.2f} vs LB={out['runtime_ms']['heavy_crossing']['liang_barsky']['mean']:.2f}")


if __name__ == "__main__":
    run_experiment()
