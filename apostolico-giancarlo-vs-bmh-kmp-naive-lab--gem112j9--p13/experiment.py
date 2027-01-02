#!/usr/bin/env python3
"""
Exploratory R&D Experiment (P13, V3):
Apostolico-Giancarlo (AG) String Matching vs. Boyer-Moore-Horspool (BMH),
Knuth-Morris-Pratt (KMP), and Naive Search across 3 workloads (12 seeds, n=16000, m=24).
Includes median-of-5 wall-clock timing, safe log-scale error bars, and raw per-seed logs.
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

def _suffixes(pat):
    m = len(pat)
    suff = [0] * m
    suff[m - 1] = m
    g = m - 1
    f = 0
    for i in range(m - 2, -1, -1):
        if i > g and suff[i + m - 1 - f] < i - g:
            suff[i] = suff[i + m - 1 - f]
        else:
            if i < g:
                g = i
            f = i
            while g >= 0 and pat[g] == pat[g + m - 1 - f]:
                g -= 1
            suff[i] = f - g
    return suff

def _good_suffix(pat, suff):
    m = len(pat)
    gs = [m] * m
    j = 0
    for i in range(m - 1, -1, -1):
        if suff[i] == i + 1:
            while j < m - 1 - i:
                if gs[j] == m:
                    gs[j] = m - 1 - i
                j += 1
    for i in range(m - 1):
        gs[m - 1 - suff[i]] = m - 1 - i
    return gs

def apostolico_giancarlo(text, pat):
    n, m = len(text), len(pat)
    comps = 0
    matches = []
    if m == 0 or m > n:
        return matches, 0
    suff = _suffixes(pat)
    gs = _good_suffix(pat, suff)
    bc = {}
    for i in range(m - 1):
        bc[pat[i]] = m - 1 - i
    skip = [0] * m
    j = 0
    while j <= n - m:
        i = m - 1
        while i >= 0:
            k = skip[i]
            s = suff[i]
            if k > 0:
                if k > s:
                    if i + 1 == s:
                        i = -1
                    else:
                        i -= s
                    break
                else:
                    i -= k
                    if k < s:
                        break
            else:
                comps += 1
                if pat[i] == text[i + j]:
                    i -= 1
                else:
                    break
        if i < 0:
            matches.append(j)
            skip[m - 1] = m
            shift = gs[0]
        else:
            skip[m - 1] = m - 1 - i
            bc_shift = bc.get(text[i + j], m) - (m - 1 - i)
            shift = max(gs[i], bc_shift, 1)
        if shift < m:
            skip = skip[shift:] + [0] * shift
        else:
            skip = [0] * m
        j += shift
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
            length += 1
            lps[i] = length
            i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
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
    if kind == "dna_repetitive":
        alpha = "ACGT"
        pat = "".join(rng.choice(alpha) for _ in range(m))
        chunks = []
        while sum(len(c) for c in chunks) < n:
            r = rng.random()
            if r < 0.25:
                c0 = alpha[(alpha.index(pat[0]) + 1) % 4]
                chunks.append(c0 + pat[1:])
            elif r < 0.30:
                chunks.append(pat)
            else:
                chunks.append("".join(rng.choice(alpha) for _ in range(m)))
        return "".join(chunks)[:n], pat
    elif kind == "binary_periodic":
        pat = "b" + "a" * (m - 1)
        chars = ["a" if rng.random() < 0.92 else "b" for _ in range(n)]
        return "".join(chars), pat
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
    algos = {
        "apostolico_giancarlo": apostolico_giancarlo,
        "bmh": bmh,
        "kmp": kmp,
        "naive": naive,
    }
    workloads = ["dna_repetitive", "binary_periodic", "ascii_random"]
    raw = {}
    summary = {}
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

    tests = {
        "dna_bmh_minus_ag_comps": paired_t(raw["dna_repetitive"]["bmh"]["comps"], raw["dna_repetitive"]["apostolico_giancarlo"]["comps"]),
        "dna_kmp_minus_ag_comps": paired_t(raw["dna_repetitive"]["kmp"]["comps"], raw["dna_repetitive"]["apostolico_giancarlo"]["comps"]),
        "binary_bmh_minus_ag_comps": paired_t(raw["binary_periodic"]["bmh"]["comps"], raw["binary_periodic"]["apostolico_giancarlo"]["comps"]),
        "ascii_ag_minus_bmh_ms": paired_t(raw["ascii_random"]["apostolico_giancarlo"]["ms"], raw["ascii_random"]["bmh"]["ms"]),
    }

    ag_beats_bmh_dna = tests["dna_bmh_minus_ag_comps"]["mean_diff"] > 0 and tests["dna_bmh_minus_ag_comps"]["significant"]
    ag_beats_kmp_dna = tests["dna_kmp_minus_ag_comps"]["mean_diff"] > 0 and tests["dna_kmp_minus_ag_comps"]["significant"]
    bmh_faster_ascii = tests["ascii_ag_minus_bmh_ms"]["mean_diff"] > 0 and tests["ascii_ag_minus_bmh_ms"]["significant"]
    if ag_beats_bmh_dna and ag_beats_kmp_dna and bmh_faster_ascii:
        verdict = "有条件成立"
    elif ag_beats_bmh_dna and ag_beats_kmp_dna:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).resolve().parent
    result = {
        "project": "apostolico-giancarlo-vs-bmh-kmp-naive-lab--gem112j9--p13",
        "n": n,
        "m": m,
        "seeds": SEEDS,
        "timing_repeats_median": TIMING_REPEATS,
        "t_crit_df11": T_CRIT_DF11,
        "comparison_scope": "search_phase_only (preprocessing comparisons excluded; full preprocessing + skip-table shift overhead included in wall-clock ms)",
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests": tests,
        "raw_per_seed": raw,
    }
    (out_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    names = ["Apostolico-G", "BMH", "KMP", "Naive"]
    keys = ["apostolico_giancarlo", "bmh", "kmp", "naive"]
    colors = ["#0284c7", "#16a34a", "#9333ea", "#dc2626"]
    x = list(range(len(workloads)))
    w = 0.19
    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["comps_mean"] for wl in workloads]
        errs = [summary[wl][k]["comps_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[0].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[0].set_yscale("log")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["DNA Repetitive\n(|Σ|=4)", "Binary Periodic\n(|Σ|=2)", "ASCII Random\n(|Σ|=26)"])
    axes[0].set_ylabel("Search-Phase Comparisons (log scale, n=16000)")
    axes[0].set_title("Character Comparisons Across Alphabets")
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    axes[0].legend(fontsize=8)

    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["ms_mean"] for wl in workloads]
        errs = [summary[wl][k]["ms_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[1].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["DNA Repetitive\n(|Σ|=4)", "Binary Periodic\n(|Σ|=2)", "ASCII Random\n(|Σ|=26)"])
    axes[1].set_ylabel("Median-of-5 Runtime (ms, log scale)")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    axes[1].set_title(f"Runtime Comparison | {verdict_en}")
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    axes[1].legend(fontsize=8)

    fig.suptitle("P13: Apostolico-Giancarlo vs BMH, KMP & Naive (12 Seeds, n=16000, m=24)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13 V3 DONE | verdict={verdict} | ascii_ag_minus_bmh_ms t={tests['ascii_ag_minus_bmh_ms']['t_stat']:.3f}")
    for wl in workloads:
        print(f"  {wl}: " + ", ".join(f"{k}={summary[wl][k]['comps_mean']} ({summary[wl][k]['ms_mean']}ms)" for k in keys))

if __name__ == "__main__":
    main()
