#!/usr/bin/env python3
"""Exploratory R&D (P11): AMS Tug-of-War Sketch vs Count-Sketch, CMS & Exact F2."""
import bisect
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(12))
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
PRIME = (1 << 61) - 1


def paired_ttest(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    sd = math.sqrt(sum((d - mean_d) ** 2 for d in diffs) / (n - 1)) if n > 1 else 0.0
    if sd < 1e-12:
        return {"mean_diff": mean_d, "sd": 0.0, "t": None, "sig": abs(mean_d) > 1e-12, "note": "deterministic"}
    t_val = mean_d / (sd / math.sqrt(n))
    return {"mean_diff": mean_d, "sd": sd, "t": t_val, "sig": abs(t_val) > T_CRIT_11, "note": "paired_t_df11"}


def gen_zipf_stream(n_items, universe, alpha, rng):
    weights = [1.0 / ((i + 1) ** alpha) for i in range(universe)]
    tot = sum(weights)
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w / tot
        cdf.append(acc)
    return [bisect.bisect_left(cdf, rng.random()) for _ in range(n_items)]


def hash4_sign(x, coeffs):
    a, b, c, d = coeffs
    v = ((((a * x + b) % PRIME) * x + c) % PRIME * x + d) % PRIME
    return 1 if (v & 1) == 0 else -1


def hash2_bucket(x, a, b, width):
    return ((a * x + b) % PRIME) % width


def run_ams(stream, rows, cols, rng):
    coeffs = [[(rng.randrange(1, PRIME), rng.randrange(PRIME), rng.randrange(PRIME), rng.randrange(PRIME)) for _ in range(cols)] for _ in range(rows)]
    t0 = time.perf_counter()
    sums = [[0] * cols for _ in range(rows)]
    for x in stream:
        for r in range(rows):
            cr = coeffs[r]
            sr = sums[r]
            for c in range(cols):
                sr[c] += hash4_sign(x, cr[c])
    group_means = [sum(v * v for v in sr) / cols for sr in sums]
    est = statistics.median(group_means)
    return est, (time.perf_counter() - t0) * 1000.0, rows * cols


def run_countsketch(stream, rows, width, rng):
    h_ab = [(rng.randrange(1, PRIME), rng.randrange(PRIME)) for _ in range(rows)]
    s_ab = [(rng.randrange(1, PRIME), rng.randrange(PRIME)) for _ in range(rows)]
    t0 = time.perf_counter()
    tbl = [[0] * width for _ in range(rows)]
    for x in stream:
        for r in range(rows):
            idx = hash2_bucket(x, h_ab[r][0], h_ab[r][1], width)
            sgn = 1 if (((s_ab[r][0] * x + s_ab[r][1]) % PRIME) & 1) == 0 else -1
            tbl[r][idx] += sgn
    row_f2 = [sum(v * v for v in row) for row in tbl]
    est = statistics.median(row_f2)
    return est, (time.perf_counter() - t0) * 1000.0, rows * width


def run_cms(stream, rows, width, rng):
    h_ab = [(rng.randrange(1, PRIME), rng.randrange(PRIME)) for _ in range(rows)]
    t0 = time.perf_counter()
    tbl = [[0] * width for _ in range(rows)]
    for x in stream:
        for r in range(rows):
            idx = hash2_bucket(x, h_ab[r][0], h_ab[r][1], width)
            tbl[r][idx] += 1
    row_f2 = [sum(v * v for v in row) for row in tbl]
    est = min(row_f2)
    return est, (time.perf_counter() - t0) * 1000.0, rows * width


def run_exact(stream):
    t0 = time.perf_counter()
    freq = {}
    for x in stream:
        freq[x] = freq.get(x, 0) + 1
    f2 = sum(v * v for v in freq.values())
    return f2, (time.perf_counter() - t0) * 1000.0, len(freq)


def main():
    n_items, universe = 6000, 1200
    rows, cols = 5, 32  # 160 counters total for all sketches
    regimes = {"zipf_0.6": 0.6, "zipf_1.2": 1.2}
    summary = {}
    for name, alpha in regimes.items():
        errs = {m: [] for m in ("AMS-TugOfWar", "Count-Sketch-F2", "Count-Min-Sketch-F2", "Exact-F2")}
        times = {m: [] for m in errs}
        mems = {m: [] for m in errs}
        for seed in SEEDS:
            rng = random.Random(1000 + seed)
            stream = gen_zipf_stream(n_items, universe, alpha, rng)
            exact, t_ex, mem_ex = run_exact(stream)
            ams, t_ams, mem_ams = run_ams(stream, rows, cols, random.Random(2000 + seed))
            cs, t_cs, mem_cs = run_countsketch(stream, rows, cols, random.Random(3000 + seed))
            cms, t_cms, mem_cms = run_cms(stream, rows, cols, random.Random(4000 + seed))
            for k, est, tm, mm in [
                ("AMS-TugOfWar", ams, t_ams, mem_ams),
                ("Count-Sketch-F2", cs, t_cs, mem_cs),
                ("Count-Min-Sketch-F2", cms, t_cms, mem_cms),
                ("Exact-F2", exact, t_ex, mem_ex),
            ]:
                errs[k].append(abs(est - exact) / exact)
                times[k].append(tm)
                mems[k].append(mm)
        summary[name] = {
            "rel_error_mean": {k: statistics.mean(v) for k, v in errs.items()},
            "rel_error_sd": {k: statistics.stdev(v) for k, v in errs.items()},
            "time_ms_mean": {k: statistics.mean(v) for k, v in times.items()},
            "counters_mean": {k: statistics.mean(v) for k, v in mems.items()},
            "ttest_ams_vs_cms": paired_ttest(errs["AMS-TugOfWar"], errs["Count-Min-Sketch-F2"]),
            "ttest_ams_vs_cs": paired_ttest(errs["AMS-TugOfWar"], errs["Count-Sketch-F2"]),
            "ttest_cs_vs_cms": paired_ttest(errs["Count-Sketch-F2"], errs["Count-Min-Sketch-F2"]),
        }

    # Evaluate hypothesis honestly (require statistical significance in both branches)
    ams_beats_cms_06 = (
        summary["zipf_0.6"]["rel_error_mean"]["AMS-TugOfWar"] < summary["zipf_0.6"]["rel_error_mean"]["Count-Min-Sketch-F2"]
        and summary["zipf_0.6"]["ttest_ams_vs_cms"]["sig"]
    )
    ams_beats_cms_12 = (
        summary["zipf_1.2"]["rel_error_mean"]["AMS-TugOfWar"] < summary["zipf_1.2"]["rel_error_mean"]["Count-Min-Sketch-F2"]
        and summary["zipf_1.2"]["ttest_ams_vs_cms"]["sig"]
    )
    ams_beats_cs_12 = (
        summary["zipf_1.2"]["rel_error_mean"]["AMS-TugOfWar"] < summary["zipf_1.2"]["rel_error_mean"]["Count-Sketch-F2"]
        and summary["zipf_1.2"]["ttest_ams_vs_cs"]["sig"]
    )
    if ams_beats_cms_06 and ams_beats_cs_12:
        verdict = "成立"
    elif ams_beats_cms_06 or ams_beats_cms_12:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {"project": "P11", "seeds": len(SEEDS), "budget_counters": rows * cols, "verdict": verdict, "regimes": summary}
    Path("results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # Plot (use log scale on Zipf alpha=0.6 panel so AMS & CS bars are clearly readable alongside CMS)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    methods = ["AMS-TugOfWar", "Count-Sketch-F2", "Count-Min-Sketch-F2"]
    colors = ["#2563eb", "#059669", "#dc2626"]
    x = range(len(methods))
    for idx_p, (ax, rname, title, use_log) in enumerate([
        (axes[0], "zipf_0.6", "Zipf alpha=0.6 (Moderate Skew, Log Scale)", True),
        (axes[1], "zipf_1.2", "Zipf alpha=1.2 (Heavy Tail, Linear Scale)", False),
    ]):
        means = [summary[rname]["rel_error_mean"][m] * 100 for m in methods]
        sds = [summary[rname]["rel_error_sd"][m] * 100 for m in methods]
        if use_log:
            # Clamp lower error bars above 0 for log axis
            low_err = [min(s, m * 0.65) for m, s in zip(means, sds)]
            bars = ax.bar(x, means, yerr=[low_err, sds], capsize=5, color=colors, alpha=0.88, width=0.56)
            ax.set_yscale("log")
            ax.set_ylim(1.0, max(m + s for m, s in zip(means, sds)) * 3.0)
            for b, m, s in zip(bars, means, sds):
                ax.text(b.get_x() + b.get_width() / 2, (m + s) * 1.18, f"{m:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        else:
            bars = ax.bar(x, means, yerr=sds, capsize=5, color=colors, alpha=0.88, width=0.56)
            ymax = max(m + s for m, s in zip(means, sds)) * 1.28 + 1.0
            ax.set_ylim(0, ymax)
            for b, m, s in zip(bars, means, sds):
                ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.025, f"{m:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        ax.set_xticks(list(x))
        ax.set_xticklabels(["AMS\nTug-of-War", "Count-Sketch\n(F2)", "Count-Min\nSketch (F2)"], fontsize=9)
        ax.set_ylabel("Relative F2 Error (%) — Lower is Better")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35, which="both")
    fig.suptitle(f"P11: F2 Moment Estimation Under Fixed 160-Counter Budget (12 Seeds) | Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig("benchmark_plot.png")
    plt.close(fig)
    print(f"P11 DONE verdict={verdict} z06={summary['zipf_0.6']['rel_error_mean']} z12={summary['zipf_1.2']['rel_error_mean']}")


if __name__ == "__main__":
    main()
