#!/usr/bin/env python3
"""Exploratory R&D (P11): Z-Order (Morton) Curve vs Row-Major vs 1D Stripe Spatial Range Queries."""
import bisect
import json
import math
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))  # 12 seeds
T_CRIT_11 = 2.201

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11}

def morton2d(x, y):
    # 10-bit coordinates -> 20-bit Morton code
    def part1by1(n):
        n &= 0x0000ffff
        n = (n | (n << 8)) & 0x00ff00ff
        n = (n | (n << 4)) & 0x0f0f0f0f
        n = (n | (n << 2)) & 0x33333333
        n = (n | (n << 1)) & 0x55555555
        return n
    return (part1by1(y) << 1) | part1by1(x)

def morton_ranges(x0, y0, x1, y1, max_depth=4):
    # Recursive quadtree decomposition of query box into Z-order intervals
    intervals = []
    def decompose(bx0, by0, bx1, by1, depth):
        if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
            return
        if (x0 <= bx0 and bx1 <= x1 and y0 <= by0 and by1 <= y1) or depth >= max_depth or (bx0 == bx1 and by0 == by1):
            intervals.append((morton2d(bx0, by0), morton2d(bx1, by1)))
            return
        mx = (bx0 + bx1) // 2
        my = (by0 + by1) // 2
        decompose(bx0, by0, mx, my, depth + 1)
        decompose(mx + 1, by0, bx1, my, depth + 1)
        decompose(bx0, my + 1, mx, by1, depth + 1)
        decompose(mx + 1, my + 1, bx1, by1, depth + 1)
    decompose(0, 0, 1023, 1023, 0)
    intervals.sort()
    merged = []
    for lo, hi in intervals:
        if merged and lo <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged

def run_seed(seed):
    rng = random.Random(seed)
    N = 6000
    pts = [(rng.randint(0, 1023), rng.randint(0, 1023)) for _ in range(N)]

    # Index 1: Z-Order Morton
    z_idx = sorted((morton2d(x, y), x, y) for x, y in pts)
    z_keys = [r[0] for r in z_idx]

    # Index 2: Row-Major (y, x)
    rm_idx = sorted((y, x) for x, y in pts)
    rm_y = [r[0] for r in rm_idx]

    # Index 3: 1D X-Stripe (32 stripes of width 32)
    stripes = [[] for _ in range(32)]
    for x, y in pts:
        stripes[x >> 5].append((x, y))

    def eval_queries(queries):
        z_cand = rm_cand = st_cand = 0
        t0 = time.perf_counter()
        z_hits = 0
        for x0, y0, x1, y1 in queries:
            for lo, hi in morton_ranges(x0, y0, x1, y1):
                i = bisect.bisect_left(z_keys, lo)
                j = bisect.bisect_right(z_keys, hi)
                z_cand += (j - i)
                for k in range(i, j):
                    _, px, py = z_idx[k]
                    if x0 <= px <= x1 and y0 <= py <= y1:
                        z_hits += 1
        t_z = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        rm_hits = 0
        for x0, y0, x1, y1 in queries:
            i = bisect.bisect_left(rm_y, y0)
            j = bisect.bisect_right(rm_y, y1)
            rm_cand += (j - i)
            for k in range(i, j):
                py, px = rm_idx[k]
                if x0 <= px <= x1:
                    rm_hits += 1
        t_rm = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        st_hits = 0
        for x0, y0, x1, y1 in queries:
            for sb in range(x0 >> 5, (x1 >> 5) + 1):
                bucket = stripes[sb]
                st_cand += len(bucket)
                for px, py in bucket:
                    if x0 <= px <= x1 and y0 <= py <= y1:
                        st_hits += 1
        t_st = (time.perf_counter() - t0) * 1000.0
        assert z_hits == rm_hits == st_hits, f"Recall mismatch: {z_hits} vs {rm_hits} vs {st_hits}"
        return {
            "z_cand": z_cand / len(queries), "rm_cand": rm_cand / len(queries), "st_cand": st_cand / len(queries),
            "z_ms": t_z, "rm_ms": t_rm, "st_ms": t_st, "hits": z_hits
        }

    sq_q = [(x, y, x + 96, y + 96) for x, y in ((rng.randint(0, 920), rng.randint(0, 920)) for _ in range(120))]
    strip_q = [(x, y, x + 512, y + 32) for x, y in ((rng.randint(0, 500), rng.randint(0, 980)) for _ in range(120))]
    return {"square": eval_queries(sq_q), "strip": eval_queries(strip_q)}

def main():
    per_seed = [run_seed(s) for s in SEEDS]
    def avg(regime, k): return sum(r[regime][k] for r in per_seed) / len(per_seed)
    sq_z, sq_rm, sq_st = avg("square","z_cand"), avg("square","rm_cand"), avg("square","st_cand")
    st_z, st_rm, st_st = avg("strip","z_cand"), avg("strip","rm_cand"), avg("strip","st_cand")

    sq_red_rm = 1.0 - sq_z / sq_rm
    sq_red_st = 1.0 - sq_z / sq_st
    st_red_rm = 1.0 - st_z / st_rm

    t_sq_rm = paired_t([r["square"]["rm_cand"] for r in per_seed], [r["square"]["z_cand"] for r in per_seed])
    t_sq_st = paired_t([r["square"]["st_cand"] for r in per_seed], [r["square"]["z_cand"] for r in per_seed])
    t_st_rm = paired_t([r["strip"]["rm_cand"] for r in per_seed], [r["strip"]["z_cand"] for r in per_seed])

    # Evaluate hypothesis: >=60% cand reduction on square AND >=30% on 16:1 horizontal strip
    sq_pass = sq_red_rm >= 0.60 and sq_red_st >= 0.60 and t_sq_rm["significant"]
    strip_pass = st_red_rm >= 0.30 and t_st_rm["significant"]
    if sq_pass and strip_pass:
        verdict = "成立"
    elif sq_pass and not strip_pass:
        verdict = "有条件成立"
    elif not sq_pass and strip_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "seeds": len(SEEDS),
        "square_avg_candidates": {"z_order": round(sq_z, 2), "row_major": round(sq_rm, 2), "x_stripe": round(sq_st, 2)},
        "strip_avg_candidates": {"z_order": round(st_z, 2), "row_major": round(st_rm, 2), "x_stripe": round(st_st, 2)},
        "square_reduction_vs_rm": round(sq_red_rm, 4),
        "square_reduction_vs_stripe": round(sq_red_st, 4),
        "strip_reduction_vs_rm": round(st_red_rm, 4),
        "square_avg_ms": {"z_order": round(avg("square","z_ms"), 3), "row_major": round(avg("square","rm_ms"), 3), "x_stripe": round(avg("square","st_ms"), 3)},
        "strip_avg_ms": {"z_order": round(avg("strip","z_ms"), 3), "row_major": round(avg("strip","rm_ms"), 3), "x_stripe": round(avg("strip","st_ms"), 3)},
        "t_test_square_rm_minus_z": t_sq_rm,
        "t_test_square_st_minus_z": t_sq_st,
        "t_test_strip_rm_minus_z": t_st_rm,
        "verdict": verdict
    }
    with open("zorder-morton-vs-rowmajor-stripe-spatial-lab--gem89l4--p11/results.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=140)
    labels = ["Z-Order\n(Morton)", "Row-Major\n(Y, X)", "1D X-Stripe\n(32 buckets)"]
    colors = ["#2563eb", "#f97316", "#64748b"]
    for ax, reg, title in [(axes[0], "square", "Square Queries (96×96)"), (axes[1], "strip", "Horizontal Strip Queries (512×32)")]:
        vals = [avg(reg,"z_cand"), avg(reg,"rm_cand"), avg(reg,"st_cand")]
        bars = ax.bar(labels, vals, color=colors, width=0.55)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean Candidates Scanned / Query")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.02, f"{v:.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_ylim(0, max(vals)*1.18)
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P11: Z-Order Morton vs Row-Major & X-Stripe (12 Seeds) — Verdict: {en_v}", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig("zorder-morton-vs-rowmajor-stripe-spatial-lab--gem89l4--p11/benchmark_plot.png")
    plt.close()
    print("P11 DONE:", json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
