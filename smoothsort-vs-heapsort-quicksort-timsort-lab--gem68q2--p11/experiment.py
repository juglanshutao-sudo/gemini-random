#!/usr/bin/env python3
"""12-seed reproducible benchmark: Smoothsort vs Heapsort vs Quicksort vs Natural-MergeSort."""
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(100, 112))
N = 2000
T_CRIT_DF11 = 2.201


def paired_ttest(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(math.sqrt(max(var_d, 0.0)), 4),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant_005": abs(t_stat) > T_CRIT_DF11,
    }


# --- True Dijkstra Smoothsort (Leonardo Heaps) ---
LP = [1, 1]
while LP[-1] < 10**7:
    LP.append(LP[-1] + LP[-2] + 1)


def smoothsort(arr):
    a = list(arr)
    n = len(a)
    if n <= 1:
        return a, 0
    cmps = 0

    def lt(x, y):
        nonlocal cmps
        cmps += 1
        return x < y

    # Clean textbook Leonardo Smoothsort implementation (Schwarz / Dijkstra)
    def sift2(pshift, head):
        val = a[head]
        while pshift > 1:
            rt = head - 1
            lf = head - 1 - LP[pshift - 2]
            if not lt(val, a[lf]) and not lt(val, a[rt]):
                break
            if lt(a[lf], a[rt]):
                a[head] = a[rt]
                head = rt
                pshift -= 2
            else:
                a[head] = a[lf]
                head = lf
                pshift -= 1
        a[head] = val
    def ctz(x):
        return (x & -x).bit_length() - 1

    def do_trinkle(p, pshift, head, trusty):
        val = a[head]
        while p != 1:
            stepson = head - LP[pshift]
            if not lt(val, a[stepson]):
                break
            if not trusty and pshift > 1:
                rt = head - 1
                lf = head - 1 - LP[pshift - 2]
                if not lt(a[lf], a[stepson]) or not lt(a[rt], a[stepson]):
                    break
            a[head] = a[stepson]
            head = stepson
            trail = ctz(p & ~1)
            p >>= trail
            pshift += trail
            trusty = False
        if not trusty:
            a[head] = val
            sift2(pshift, head)

    p = 1
    pshift = 1
    for head in range(1, n):
        if (p & 3) == 3:
            sift2(pshift, head - 1)
            p >>= 2
            pshift += 2
        else:
            if LP[pshift - 1] >= n - head:
                do_trinkle(p, pshift, head - 1, False)
            else:
                sift2(pshift, head - 1)
            if pshift == 1:
                p <<= 1
                pshift -= 1
            else:
                p <<= (pshift - 1)
                pshift = 1
        p |= 1

    do_trinkle(p, pshift, n - 1, False)

    for head in range(n - 1, 0, -1):
        if pshift <= 1:
            p &= ~1
            trail = ctz(p)
            p >>= trail
            pshift += trail
        else:
            p <<= 2
            p ^= 7
            pshift -= 2
            do_trinkle(p >> 1, pshift + 1, head - LP[pshift] - 1, True)
            do_trinkle(p, pshift, head - 1, True)

    return a, cmps


def heapsort(arr):
    a = list(arr)
    n = len(a)
    cmps = 0

    def sift_down(start, end):
        nonlocal cmps
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end:
                cmps += 1
                if a[child] < a[child + 1]:
                    child += 1
            cmps += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break

    for start in range((n - 2) // 2, -1, -1):
        sift_down(start, n - 1)
    for end in range(n - 1, 0, -1):
        a[end], a[0] = a[0], a[end]
        sift_down(0, end - 1)
    return a, cmps


def quicksort_med3(arr):
    a = list(arr)
    cmps = 0
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo <= 15:
            for i in range(lo + 1, hi + 1):
                key = a[i]
                j = i - 1
                while j >= lo:
                    cmps += 1
                    if a[j] > key:
                        a[j + 1] = a[j]
                        j -= 1
                    else:
                        break
                a[j + 1] = key
            continue
        mid = (lo + hi) // 2
        cmps += 1
        if a[mid] < a[lo]:
            a[lo], a[mid] = a[mid], a[lo]
        cmps += 1
        if a[hi] < a[lo]:
            a[lo], a[hi] = a[hi], a[lo]
        cmps += 1
        if a[mid] < a[hi]:
            a[mid], a[hi] = a[hi], a[mid]
        pivot = a[hi]
        i = lo - 1
        for j in range(lo, hi):
            cmps += 1
            if a[j] <= pivot:
                i += 1
                a[i], a[j] = a[j], a[i]
        a[i + 1], a[hi] = a[hi], a[i + 1]
        p = i + 1
        if p - 1 - lo > hi - (p + 1):
            stack.append((lo, p - 1))
            stack.append((p + 1, hi))
        else:
            stack.append((p + 1, hi))
            stack.append((lo, p - 1))
    return a, cmps


def natural_mergesort(arr):
    a = list(arr)
    n = len(a)
    cmps = 0
    # Detect natural ascending/descending runs (Timsort-style)
    runs = []
    i = 0
    while i < n:
        start = i
        if i + 1 < n:
            cmps += 1
            if a[i + 1] < a[i]:
                i += 2
                while i < n:
                    cmps += 1
                    if a[i] < a[i - 1]:
                        i += 1
                    else:
                        break
                a[start:i] = reversed(a[start:i])
            else:
                i += 2
                while i < n:
                    cmps += 1
                    if a[i] >= a[i - 1]:
                        i += 1
                    else:
                        break
        else:
            i += 1
        runs.append((start, i))

    while len(runs) > 1:
        new_runs = []
        for idx in range(0, len(runs), 2):
            if idx + 1 == len(runs):
                new_runs.append(runs[idx])
                continue
            l1, r1 = runs[idx]
            l2, r2 = runs[idx + 1]
            left = a[l1:r1]
            right = a[l2:r2]
            p1 = p2 = 0
            k = l1
            while p1 < len(left) and p2 < len(right):
                cmps += 1
                if left[p1] <= right[p2]:
                    a[k] = left[p1]; p1 += 1
                else:
                    a[k] = right[p2]; p2 += 1
                k += 1
            while p1 < len(left):
                a[k] = left[p1]; p1 += 1; k += 1
            while p2 < len(right):
                a[k] = right[p2]; p2 += 1; k += 1
            new_runs.append((l1, r2))
        runs = new_runs
    return a, cmps


def gen_nearly_sorted(n, rng, swap_frac=0.01):
    arr = list(range(n))
    for _ in range(int(n * swap_frac)):
        i = rng.randrange(n)
        j = max(0, min(n - 1, i + rng.randint(-15, 15)))
        arr[i], arr[j] = arr[j], arr[i]
    return arr


def gen_random(n, rng):
    arr = list(range(n))
    rng.shuffle(arr)
    return arr


def main():
    algos = {
        "Smoothsort": smoothsort,
        "Heapsort": heapsort,
        "Quicksort": quicksort_med3,
        "NaturalMerge": natural_mergesort,
    }
    workloads = {
        "nearly_sorted": gen_nearly_sorted,
        "random": gen_random,
    }
    data = {w: {k: {"cmps": [], "ms": []} for k in algos} for w in workloads}

    for seed in SEEDS:
        for wname, gen in workloads.items():
            rng = random.Random(seed * 31 + (1 if wname == "random" else 0))
            arr = gen(N, rng)
            expected = sorted(arr)
            for aname, fn in algos.items():
                t0 = time.perf_counter()
                out, cmps = fn(arr)
                dt = (time.perf_counter() - t0) * 1000.0
                assert out == expected, f"{aname} failed sort on {wname} seed={seed}"
                data[wname][aname]["cmps"].append(cmps)
                data[wname][aname]["ms"].append(dt)

    summary = {}
    for wname in workloads:
        summary[wname] = {}
        for aname in algos:
            cs = data[wname][aname]["cmps"]
            ms = data[wname][aname]["ms"]
            summary[wname][aname] = {
                "mean_cmps": round(sum(cs) / len(cs), 2),
                "std_cmps": round(math.sqrt(sum((x - sum(cs)/len(cs))**2 for x in cs)/(len(cs)-1)), 2),
                "mean_ms": round(sum(ms) / len(ms), 3),
            }

    t_near_vs_heap = paired_ttest(data["nearly_sorted"]["Smoothsort"]["cmps"], data["nearly_sorted"]["Heapsort"]["cmps"])
    t_rand_vs_heap = paired_ttest(data["random"]["Smoothsort"]["cmps"], data["random"]["Heapsort"]["cmps"])
    near_reduction_pct = (1.0 - summary["nearly_sorted"]["Smoothsort"]["mean_cmps"] / summary["nearly_sorted"]["Heapsort"]["mean_cmps"]) * 100.0
    rand_ratio = summary["random"]["Smoothsort"]["mean_cmps"] / summary["random"]["Heapsort"]["mean_cmps"]

    cond1 = near_reduction_pct >= 45.0 and t_near_vs_heap["significant_005"] and t_near_vs_heap["mean_diff"] < 0
    cond2 = rand_ratio <= 1.35
    if cond1 and cond2:
        verdict = "成立"
    elif cond1 or cond2:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "experiment": "Smoothsort vs Heapsort vs Quicksort vs NaturalMerge (n=2000, 12 seeds)",
        "seeds": SEEDS,
        "summary": summary,
        "metrics": {
            "nearly_sorted_cmp_reduction_vs_heapsort_pct": round(near_reduction_pct, 2),
            "random_cmp_ratio_vs_heapsort": round(rand_ratio, 4),
        },
        "paired_tests": {
            "smoothsort_vs_heapsort_nearly_sorted": t_near_vs_heap,
            "smoothsort_vs_heapsort_random": t_rand_vs_heap,
        },
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    names = list(algos.keys())
    colors = ["#2563eb", "#64748b", "#10b981", "#f59e0b"]
    for ax, (wname, title) in zip(axes, [("nearly_sorted", "Nearly-Sorted (1% local swaps, n=2000)"), ("random", "Uniform Random Permutation (n=2000)")]):
        means = [summary[wname][k]["mean_cmps"] for k in names]
        stds = [summary[wname][k]["std_cmps"] for k in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=colors, edgecolor="#1e293b", linewidth=0.8)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_ylabel("Exact Element Comparisons (mean ± SD)", fontsize=9.5)
        ax.set_ylim(0, max(means) * 1.22)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, m + max(means) * 0.03, f"{m:,.0f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"Smoothsort vs Baselines (12 Seeds) | Near Reduction={near_reduction_pct:.1f}%, Rand Ratio={rand_ratio:.2f}x", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict} near_red={near_reduction_pct:.2f}% rand_ratio={rand_ratio:.3f}x t_near={t_near_vs_heap['t_stat']}")


if __name__ == "__main__":
    main()
