#!/usr/bin/env python3
"""Exploratory R&D: Pure-Python LSD Radix Sort vs 3-Way QuickSort vs HeapSort vs C-Backed Timsort."""
import json, math, random, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10301, 10313))
T_CRIT_11 = 2.201
N = 4000

def paired_t_stat(a, b):
    diffs = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_d = float(np.mean(diffs))
    sd = float(np.std(diffs, ddof=1))
    t_val = mean_d / (sd / math.sqrt(len(diffs))) if sd > 1e-15 else 0.0
    return mean_d, sd, float(t_val)

def lsd_radix_sort(arr):
    a = list(arr)
    if any((not isinstance(x, int)) or x < 0 or x >= (1 << 32) for x in a):
        raise ValueError("lsd_radix_sort requires unsigned 32-bit integers in [0, 2^32 - 1]")
    for shift in (0, 8, 16, 24):
        buckets = [[] for _ in range(256)]
        for x in a:
            buckets[(x >> shift) & 0xFF].append(x)
        a = [x for b in buckets for x in b]
    return a

def quicksort_3way(arr):
    a = list(arr)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo <= 16:
            for i in range(lo + 1, hi + 1):
                v = a[i]; j = i - 1
                while j >= lo and a[j] > v:
                    a[j + 1] = a[j]; j -= 1
                a[j + 1] = v
            continue
        mid = (lo + hi) >> 1
        pivot = a[mid]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]; lt += 1; i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]; gt -= 1
            else:
                i += 1
        if lt - 1 > lo: stack.append((lo, lt - 1))
        if hi > gt + 1: stack.append((gt + 1, hi))
    return a

def heapsort(arr):
    a = list(arr)
    n = len(a)
    for start in range((n - 2) // 2, -1, -1):
        root = start
        while True:
            child = 2 * root + 1
            if child >= n: break
            if child + 1 < n and a[child] < a[child + 1]:
                child += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        root = 0
        while True:
            child = 2 * root + 1
            if child >= end: break
            if child + 1 < end and a[child] < a[child + 1]:
                child += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break
    return a

def gen_data(dist, seed):
    rng = random.Random(seed)
    if dist == "uniform_32bit":
        return [rng.getrandbits(32) for _ in range(N)]
    elif dist == "nearly_sorted":
        a = list(range(N))
        for _ in range(int(N * 0.02)):
            i, j = rng.randrange(N), rng.randrange(N)
            a[i], a[j] = a[j], a[i]
        return a
    else:
        return [rng.choice([10, 200, 3000, 40000, 500000, 6000000, 70000000, 800000000]) for _ in range(N)]

def run_dist(dist):
    algos = {
        "LSD_Radix_Py": lsd_radix_sort,
        "QuickSort3_Py": quicksort_3way,
        "HeapSort_Py": heapsort,
        "Timsort_C": sorted,
    }
    # Warmup pass to eliminate cold-start timing bias
    warm = gen_data(dist, SEEDS[0] - 1)[:256]
    for fn in algos.values():
        fn(warm)
    times = {k: [] for k in algos}
    for seed in SEEDS:
        data = gen_data(dist, seed)
        ref = sorted(data)
        for name, fn in algos.items():
            t0 = time.perf_counter()
            out = fn(data)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            assert out == ref, f"Sort mismatch in {name} on {dist}"
            times[name].append(dt_ms)
    summary = {k: {"mean_ms": float(np.mean(v)), "std_ms": float(np.std(v, ddof=1)), "per_seed": v}
               for k, v in times.items()}
    comps = {}
    for other in ("QuickSort3_Py", "HeapSort_Py", "Timsort_C"):
        md, sd, tv = paired_t_stat(times["LSD_Radix_Py"], times[other])
        comps[f"Radix_vs_{other}"] = {
            "mean_diff_ms": md, "std_diff_ms": sd, "t_stat": tv, "df": len(SEEDS) - 1,
            "t_crit": T_CRIT_11, "significant": abs(tv) > T_CRIT_11
        }
    return summary, comps

def main():
    su, cu = run_dist("uniform_32bit")
    sn, cn = run_dist("nearly_sorted")
    sf, cf = run_dist("few_unique")

    beats_py_unif = (cu["Radix_vs_QuickSort3_Py"]["mean_diff_ms"] < 0 and cu["Radix_vs_QuickSort3_Py"]["significant"]
                     and cu["Radix_vs_HeapSort_Py"]["mean_diff_ms"] < 0 and cu["Radix_vs_HeapSort_Py"]["significant"])
    loses_timsort = cu["Radix_vs_Timsort_C"]["mean_diff_ms"] > 0 and cu["Radix_vs_Timsort_C"]["significant"]
    loses_qs_few = cf["Radix_vs_QuickSort3_Py"]["mean_diff_ms"] > 0 and cf["Radix_vs_QuickSort3_Py"]["significant"]

    if beats_py_unif and not loses_timsort:
        verdict = "成立"
    elif beats_py_unif and (loses_timsort or loses_qs_few):
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Pure-Python LSD Radix Sort vs 3-Way QuickSort vs HeapSort vs C-Backed Timsort",
        "seeds": SEEDS, "n": N,
        "hypothesis": "Pure-Python 256-radix LSD Radix Sort significantly outperforms pure-Python 3-way QuickSort and HeapSort on 32-bit uniform integers (|t|>2.201), while C-backed Timsort and few-unique/nearly-sorted adaptive algorithms outperform it on structured inputs.",
        "failure_criterion": "Falsified if LSD Radix Sort fails to beat pure-Python QuickSort and HeapSort on uniform 32-bit integers; '有条件成立' if it beats pure-Python comparison sorts on uniform data but loses to C Timsort or adaptive sorts on structured data.",
        "verdict": verdict,
        "uniform_32bit": {"summary": su, "comparisons": cu},
        "nearly_sorted": {"summary": sn, "comparisons": cn},
        "few_unique": {"summary": sf, "comparisons": cf},
    }
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.4), dpi=150)
    names = ["LSD_Radix_Py", "QuickSort3_Py", "HeapSort_Py", "Timsort_C"]
    short = ["LSD Radix\n(Py)", "QuickSort3\n(Py)", "HeapSort\n(Py)", "Timsort\n(C)"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    for ax, title, summ in [(axes[0], "Uniform 32-bit", su), (axes[1], "Nearly Sorted (2% swap)", sn), (axes[2], "Few Unique (8 vals)", sf)]:
        means = [summ[n]["mean_ms"] for n in names]
        stds = [summ[n]["std_ms"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=3.5, color=colors, alpha=0.88, width=0.58)
        ax.set_xticks(x); ax.set_xticklabels(short, fontsize=8.5)
        ax.set_ylabel("Wall Time (ms)", fontsize=9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
        ymax = max(m + sd for m, sd in zip(means, stds))
        ax.set_ylim(0, ymax * 1.20)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width()/2, m + sd + ymax*0.025, f"{m:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Sorting Runtime (N={N}, 12 seeds)  |  Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13 DONE | verdict={verdict} | Unif Radix={su['LSD_Radix_Py']['mean_ms']:.2f}ms QS3={su['QuickSort3_Py']['mean_ms']:.2f}ms Heap={su['HeapSort_Py']['mean_ms']:.2f}ms Tim={su['Timsort_C']['mean_ms']:.2f}ms")

if __name__ == "__main__":
    main()
