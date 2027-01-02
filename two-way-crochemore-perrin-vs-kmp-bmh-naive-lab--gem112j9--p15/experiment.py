#!/usr/bin/env python3
"""
Exploratory R&D Experiment (P15, V3):
Crochemore-Perrin Two-Way String Matching (strict O(1) space, <=2n comparisons)
vs. KMP, Boyer-Moore-Horspool (BMH), and Naive Search across 3 workloads
(12 seeds, n=16000, m=24).
V3 fixes: strict O(1) periodicity check without slice allocation, genuinely periodic
pattern pat='ab'*12 exercising Two-Way's periodic=True + memory branch, median-of-5
timing, safe log-scale error bars, and KMP-vs-Two-Way paired t-test.
"""
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(202701, 202713))
T_CRIT_DF11 = 2.201
TIMING_REPEATS = 5

def _max_suffix(pat, reverse=False):
    m = len(pat)
    ms = -1
    j = 0
    k = p = 1
    while j + k < m:
        a = pat[j + k]
        b = pat[ms + k]
        if (a < b) if not reverse else (a > b):
            j += k
            k = 1
            p = j - ms
        elif a == b:
            if k != p:
                k += 1
            else:
                j += p
                k = 1
        else:
            ms = j
            j = ms + 1
            k = p = 1
    return ms, p

def critical_factorization(pat):
    i1, p1 = _max_suffix(pat, reverse=False)
    i2, p2 = _max_suffix(pat, reverse=True)
    if i1 > i2:
        ell, per = i1, p1
    else:
        ell, per = i2, p2
    m = len(pat)
    # Strict O(1)-space check: is pat[0..ell] == pat[per..per+ell]?
    periodic = (ell + 1 + per <= m)
    if periodic:
        for idx in range(ell + 1):
            if pat[idx] != pat[per + idx]:
                periodic = False
                break
    return ell, per, periodic

def two_way(text, pat):
    n, m = len(text), len(pat)
    comps = 0
    matches = []
    if m == 0 or m > n:
        return matches, 0
    ell, per, periodic = critical_factorization(pat)

    if periodic:
        j = 0
        memory = -1
        while j <= n - m:
            i = max(ell, memory) + 1
            while i < m:
                comps += 1
                if pat[i] == text[j + i]:
                    i += 1
                else:
                    break
            if i >= m:
                i = ell
                while i > memory:
                    comps += 1
                    if pat[i] == text[j + i]:
                        i -= 1
                    else:
                        break
                if i <= memory:
                    matches.append(j)
                j += per
                memory = m - per - 1
            else:
                j += (i - ell)
                memory = -1
    else:
        per = max(ell + 1, m - ell - 1) + 1
        j = 0
        while j <= n - m:
            i = ell + 1
            while i < m:
                comps += 1
                if pat[i] == text[j + i]:
                    i += 1
                else:
                    break
            if i >= m:
                i = ell
                while i >= 0:
                    comps += 1
                    if pat[i] == text[j + i]:
                        i -= 1
                    else:
                        break
                if i < 0:
                    matches.append(j)
                j += per
            else:
                j += (i - ell)
    return matches, comps

def kmp(text, pat):
    n, m = len(text), len(pat)
    comps = 0
    matches = []
    if m == 0 or m > n:
        return matches, 0
    lps = [0] * m
    length = 0
    i = 1
    while i < m:
        if pat[i] == pat[length]:
            length += 1; lps[i] = length; i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0; i += 1
    i = j = 0
    while i < n:
        comps += 1
        if text[i] == pat[j]:
            i += 1; j += 1
            if j == m:
                matches.append(i - m)
                j = lps[j - 1]
        elif j != 0:
            j = lps[j - 1]
        else:
            i += 1
    return matches, comps

def bmh(text, pat):
    n, m = len(text), len(pat)
    comps = 0
    matches = []
    if m == 0 or m > n:
        return matches, 0
    shift = {pat[i]: m - 1 - i for i in range(m - 1)}
    j = 0
    while j <= n - m:
        i = m - 1
        while i >= 0:
            comps += 1
            if pat[i] == text[j + i]:
                i -= 1
            else:
                break
        if i < 0:
            matches.append(j)
        j += shift.get(text[j + m - 1], m)
    return matches, comps

def naive(text, pat):
    n, m = len(text), len(pat)
    comps = 0
    matches = []
    for j in range(n - m + 1):
        ok = True
        for i in range(m):
            comps += 1
            if text[j + i] != pat[i]:
                ok = False
                break
        if ok:
            matches.append(j)
    return matches, comps

def make_workload(kind, n, m, seed):
    rng = random.Random(seed)
    if kind == "periodic_worst":
        # Genuinely periodic pattern pat = "ab" * 12 (ell=0, per=2, periodic=True)
        # exercises Two-Way's periodic=True + memory branch while stressing BMH & Naive
        pat = "ab" * (m // 2)
        chunks = []
        while len(chunks) * 2 < n:
            if rng.random() < 0.94:
                chunks.append("ab")
            else:
                chunks.append(rng.choice(["aa", "bb"]))
        return "".join(chunks)[:n], pat
    elif kind == "dna_medium":
        alpha = "ACGT"
        pat = "".join(rng.choice(alpha) for _ in range(m))
        text = "".join(rng.choice(alpha) for _ in range(n))
        return text, pat
    elif kind == "ascii_random":
        alpha = "abcdefghijklmnopqrstuvwxyz"
        pat = "".join(rng.choice(alpha) for _ in range(m))
        text = "".join(rng.choice(alpha) for _ in range(n))
        return text, pat
    raise ValueError(kind)

def ref_find_all(text, pat):
    res = []
    pos = text.find(pat, 0)
    while pos != -1:
        res.append(pos)
        pos = text.find(pat, pos + 1)
    return res

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if len(diffs) > 1 else 0.0
    if var_d <= 1e-18:
        t_stat = float("inf") if mean_d > 0 else (float("-inf") if mean_d < 0 else 0.0)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11}

def measure_median_ms(fn, text, pat):
    matches, comps = fn(text, pat)
    times = []
    for _ in range(TIMING_REPEATS):
        t0 = time.perf_counter()
        m2, c2 = fn(text, pat)
        times.append((time.perf_counter() - t0) * 1000.0)
        assert m2 == matches and c2 == comps
    return matches, comps, statistics.median(times)

def safe_log_yerr(vals, errs):
    lo = [min(sd, m * 0.65) for m, sd in zip(vals, errs)]
    return [lo, errs]

def main():
    n, m = 16000, 24
    algos = {"two_way": two_way, "kmp": kmp, "bmh": bmh, "naive": naive}
    workloads = ["periodic_worst", "dna_medium", "ascii_random"]
    raw = {}
    summary = {}
    periodic_ell, periodic_per, periodic_flag = critical_factorization("ab" * (m // 2))
    assert periodic_flag is True, "Periodic workload must exercise periodic=True branch"

    for wl in workloads:
        raw[wl] = {k: {"comps": [], "ms": []} for k in algos}
        for seed in SEEDS:
            text, pat = make_workload(wl, n, m, seed)
            expected = ref_find_all(text, pat)
            for name, fn in algos.items():
                matches, c, dt = measure_median_ms(fn, text, pat)
                assert matches == expected, f"{name} mismatch on {wl} seed {seed}"
                raw[wl][name]["comps"].append(c)
                raw[wl][name]["ms"].append(round(dt, 4))
        summary[wl] = {}
        for name in algos:
            summary[wl][name] = {
                "comps_mean": round(statistics.mean(raw[wl][name]["comps"]), 2),
                "comps_std": round(statistics.stdev(raw[wl][name]["comps"]), 2),
                "ms_mean": round(statistics.mean(raw[wl][name]["ms"]), 3),
                "ms_std": round(statistics.stdev(raw[wl][name]["ms"]), 3),
            }

    max_tw_comps = max(raw["periodic_worst"]["two_way"]["comps"])
    tests = {
        "periodic_bmh_minus_tw_comps": paired_t(raw["periodic_worst"]["bmh"]["comps"], raw["periodic_worst"]["two_way"]["comps"]),
        "periodic_naive_minus_tw_comps": paired_t(raw["periodic_worst"]["naive"]["comps"], raw["periodic_worst"]["two_way"]["comps"]),
        "periodic_kmp_minus_tw_comps": paired_t(raw["periodic_worst"]["kmp"]["comps"], raw["periodic_worst"]["two_way"]["comps"]),
        "ascii_tw_minus_bmh_comps": paired_t(raw["ascii_random"]["two_way"]["comps"], raw["ascii_random"]["bmh"]["comps"]),
    }

    within_2n = max_tw_comps <= 2 * n
    tw_beats_bmh_periodic = tests["periodic_bmh_minus_tw_comps"]["mean_diff"] > 0 and tests["periodic_bmh_minus_tw_comps"]["significant"]
    bmh_beats_tw_ascii = tests["ascii_tw_minus_bmh_comps"]["mean_diff"] > 0 and tests["ascii_tw_minus_bmh_comps"]["significant"]
    if within_2n and tw_beats_bmh_periodic and bmh_beats_tw_ascii:
        verdict = "有条件成立"
    elif within_2n and tw_beats_bmh_periodic:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).resolve().parent
    result = {
        "project": "two-way-crochemore-perrin-vs-kmp-bmh-naive-lab--gem112j9--p15",
        "n": n,
        "m": m,
        "seeds": SEEDS,
        "timing_repeats_median": TIMING_REPEATS,
        "t_crit_df11": T_CRIT_DF11,
        "periodic_factorization": {"pattern": "ab" * (m // 2), "ell": periodic_ell, "per": periodic_per, "periodic": periodic_flag},
        "max_two_way_periodic_comps": max_tw_comps,
        "two_n_bound": 2 * n,
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests": tests,
        "raw_per_seed": raw,
    }
    (out_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    names = ["Two-Way", "KMP", "BMH", "Naive"]
    keys = ["two_way", "kmp", "bmh", "naive"]
    colors = ["#0284c7", "#9333ea", "#16a34a", "#dc2626"]
    x = list(range(len(workloads)))
    w = 0.19
    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["comps_mean"] for wl in workloads]
        errs = [summary[wl][k]["comps_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[0].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[0].axhline(2 * n, color="#334155", linestyle=":", linewidth=1.2, label="2n Theoretical Bound")
    axes[0].set_yscale("log")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Periodic Worst\n((ab)^12, periodic=True)", "DNA Random\n(|Σ|=4)", "ASCII Random\n(|Σ|=26)"])
    axes[0].set_ylabel("Character Comparisons (log scale, n=16000)")
    axes[0].set_title("Comparisons & 2n Bound Check")
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    axes[0].legend(fontsize=8)

    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["ms_mean"] for wl in workloads]
        errs = [summary[wl][k]["ms_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[1].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Periodic Worst\n((ab)^12, periodic=True)", "DNA Random\n(|Σ|=4)", "ASCII Random\n(|Σ|=26)"])
    axes[1].set_ylabel("Median-of-5 Runtime (ms, log scale)")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    axes[1].set_title(f"Runtime Comparison | {verdict_en}")
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    axes[1].legend(fontsize=8)

    fig.suptitle("P15: Crochemore-Perrin Two-Way vs KMP, BMH & Naive (12 Seeds, n=16000, m=24)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P15 V3 DONE | verdict={verdict} | periodic=True (ell={periodic_ell}, per={periodic_per}) | max_tw_periodic={max_tw_comps} <= {2*n}")
    for wl in workloads:
        print(f"  {wl}: " + ", ".join(f"{k}={summary[wl][k]['comps_mean']} ({summary[wl][k]['ms_mean']}ms)" for k in keys))

if __name__ == "__main__":
    main()
