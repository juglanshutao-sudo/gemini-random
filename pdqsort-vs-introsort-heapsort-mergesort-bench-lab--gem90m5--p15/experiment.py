#!/usr/bin/env python3
"""
Exploratory Lab P15 (gem90m5):
PDQSort (Pattern-Defeating Quicksort) vs Introsort vs Heapsort vs Bottom-Up Mergesort
across 4 input regimes (12 seeds, exact comparison counts + wall time, paired t-test df=11).
"""
import json
import math
import os
import random
import statistics
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
SEEDS = list(range(101, 113))
T_CRIT_11 = 2.201
N_ITEMS = 3000


def insertion_sort(a, lo, hi, cnt):
    for i in range(lo + 1, hi):
        key = a[i]
        j = i - 1
        while j >= lo:
            cnt[0] += 1
            if a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            else:
                break
        a[j + 1] = key


def partial_insertion_sort(a, lo, hi, cnt, limit=8):
    moves = 0
    for i in range(lo + 1, hi):
        key = a[i]
        j = i - 1
        cnt[0] += 1
        if a[j] <= key:
            continue
        # Already know a[j] > key; shift once without re-comparing
        a[j + 1] = a[j]
        j -= 1
        moves += 1
        if moves > limit:
            a[j + 1] = key
            return False
        while j >= lo:
            cnt[0] += 1
            if a[j] > key:
                a[j + 1] = a[j]
                j -= 1
                moves += 1
                if moves > limit:
                    a[j + 1] = key
                    return False
            else:
                break
        a[j + 1] = key
    return True


def sift_down(a, lo, root, end, cnt):
    while True:
        child = 2 * root + 1
        if child >= end:
            break
        if child + 1 < end:
            cnt[0] += 1
            if a[lo + child] < a[lo + child + 1]:
                child += 1
        cnt[0] += 1
        if a[lo + root] < a[lo + child]:
            a[lo + root], a[lo + child] = a[lo + child], a[lo + root]
            root = child
        else:
            break


def heapsort_range(a, lo, hi, cnt):
    n = hi - lo
    for start in range((n - 2) // 2, -1, -1):
        sift_down(a, lo, start, n, cnt)
    for end in range(n - 1, 0, -1):
        a[lo], a[lo + end] = a[lo + end], a[lo]
        sift_down(a, lo, 0, end, cnt)


def heapsort(arr):
    a = list(arr)
    cnt = [0]
    heapsort_range(a, 0, len(a), cnt)
    return a, cnt[0]


def mergesort(arr):
    a = list(arr)
    n = len(a)
    buf = [0] * n
    cnt = [0]
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                cnt[0] += 1
                if a[i] <= a[j]:
                    buf[k] = a[i]; i += 1
                else:
                    buf[k] = a[j]; j += 1
                k += 1
            while i < mid:
                buf[k] = a[i]; i += 1; k += 1
            while j < hi:
                buf[k] = a[j]; j += 1; k += 1
            a[lo:hi] = buf[lo:hi]
        width *= 2
    return a, cnt[0]


def median3(a, i, j, k, cnt):
    cnt[0] += 1
    if a[j] < a[i]:
        a[i], a[j] = a[j], a[i]
    cnt[0] += 1
    if a[k] < a[j]:
        a[j], a[k] = a[k], a[j]
        cnt[0] += 1
        if a[j] < a[i]:
            a[i], a[j] = a[j], a[i]
    return j


def introsort(arr):
    a = list(arr)
    cnt = [0]
    max_depth = 2 * (len(a).bit_length())
    stack = [(0, len(a), max_depth)]
    while stack:
        lo, hi, depth = stack.pop()
        if hi - lo <= 16:
            insertion_sort(a, lo, hi, cnt)
            continue
        if depth == 0:
            heapsort_range(a, lo, hi, cnt)
            continue
        mid = (lo + hi) // 2
        pidx = median3(a, lo, mid, hi - 1, cnt)
        pivot = a[pidx]
        i, j = lo, hi - 1
        while True:
            while True:
                cnt[0] += 1
                if a[i] < pivot:
                    i += 1
                else:
                    break
            while True:
                cnt[0] += 1
                if a[j] > pivot:
                    j -= 1
                else:
                    break
            if i >= j:
                break
            a[i], a[j] = a[j], a[i]
            i += 1
            j -= 1
        stack.append((lo, j + 1, depth - 1))
        stack.append((j + 1, hi, depth - 1))
    return a, cnt[0]


def partition_right(a, lo, hi, cnt):
    """Orson Peters PDQSort partition_right: elements < pivot on left, >= pivot on right; returns (pivot_pos, already_partitioned)."""
    pivot = a[lo]
    first = lo + 1
    last = hi - 1
    while first <= last:
        cnt[0] += 1
        if a[first] < pivot:
            first += 1
        else:
            break
    if first == lo + 1:
        while first <= last:
            cnt[0] += 1
            if not (a[last] < pivot):
                last -= 1
            else:
                break
    else:
        while first <= last:
            cnt[0] += 1
            if not (a[last] < pivot):
                last -= 1
            else:
                break
    already_partitioned = first > last
    while first < last:
        a[first], a[last] = a[last], a[first]
        first += 1
        last -= 1
        while first <= last:
            cnt[0] += 1
            if a[first] < pivot:
                first += 1
            else:
                break
        while first <= last:
            cnt[0] += 1
            if not (a[last] < pivot):
                last -= 1
            else:
                break
    pivot_pos = first - 1
    a[lo], a[pivot_pos] = a[pivot_pos], a[lo]
    return pivot_pos, already_partitioned


def partition_left(a, lo, hi, cnt):
    """Orson Peters PDQSort partition_left: elements <= pivot on left (for duplicates equal to a[lo-1]), > pivot on right."""
    pivot = a[lo]
    first = lo + 1
    last = hi - 1
    while last >= first:
        cnt[0] += 1
        if pivot < a[last]:
            last -= 1
        else:
            break
    while first <= last:
        cnt[0] += 1
        if not (pivot < a[first]):
            first += 1
        else:
            break
    while first < last:
        a[first], a[last] = a[last], a[first]
        first += 1
        last -= 1
        while last >= first:
            cnt[0] += 1
            if pivot < a[last]:
                last -= 1
            else:
                break
        while first <= last:
            cnt[0] += 1
            if not (pivot < a[first]):
                first += 1
            else:
                break
    pivot_pos = last
    a[lo], a[pivot_pos] = a[pivot_pos], a[lo]
    return pivot_pos


def pdqsort(arr):
    """Faithful Pattern-Defeating Quicksort (Orson Peters): 2-way partition_right + partition_left for duplicates + partial insertion + heapsort fallback."""
    a = list(arr)
    cnt = [0]
    bad_allowed = len(a).bit_length()
    stack = [(0, len(a), bad_allowed, True)]
    while stack:
        lo, hi, bad, leftmost = stack.pop()
        size = hi - lo
        if size <= 24:
            insertion_sort(a, lo, hi, cnt)
            continue
        mid = (lo + hi) // 2
        if size > 128:
            median3(a, lo, mid, hi - 1, cnt)
            median3(a, lo + 1, mid - 1, hi - 2, cnt)
            median3(a, lo + 2, mid + 1, hi - 3, cnt)
            pidx = median3(a, mid - 1, mid, mid + 1, cnt)
        else:
            pidx = median3(a, lo, mid, hi - 1, cnt)
        a[lo], a[pidx] = a[pidx], a[lo]

        # If previous partition's pivot equals current pivot, put all equal elements on the left and skip them
        if not leftmost:
            cnt[0] += 1
            if not (a[lo - 1] < a[lo]):
                ppos = partition_left(a, lo, hi, cnt)
                if hi - (ppos + 1) > 1:
                    stack.append((ppos + 1, hi, bad, False))
                continue

        ppos, already_partitioned = partition_right(a, lo, hi, cnt)
        l_size = ppos - lo
        r_size = hi - (ppos + 1)
        highly_unbalanced = (l_size < size // 8) or (r_size < size // 8)

        if highly_unbalanced:
            bad -= 1
            if bad <= 0:
                heapsort_range(a, lo, hi, cnt)
                continue
            if l_size >= 24:
                a[lo], a[lo + l_size // 4] = a[lo + l_size // 4], a[lo]
                a[ppos - 1], a[ppos - l_size // 4] = a[ppos - l_size // 4], a[ppos - 1]
                if l_size > 128:
                    a[lo + 1], a[lo + (l_size // 4) + 1] = a[lo + (l_size // 4) + 1], a[lo + 1]
                    a[ppos - 2], a[ppos - (l_size // 4) - 1] = a[ppos - (l_size // 4) - 1], a[ppos - 2]
            if r_size >= 24:
                a[ppos + 1], a[ppos + 1 + r_size // 4] = a[ppos + 1 + r_size // 4], a[ppos + 1]
                a[hi - 1], a[hi - r_size // 4] = a[hi - r_size // 4], a[hi - 1]
                if r_size > 128:
                    a[ppos + 2], a[ppos + 2 + r_size // 4] = a[ppos + 2 + r_size // 4], a[ppos + 2]
                    a[hi - 2], a[hi - 1 - r_size // 4] = a[hi - 1 - r_size // 4], a[hi - 2]
        elif already_partitioned:
            if partial_insertion_sort(a, lo, ppos, cnt) and partial_insertion_sort(a, ppos + 1, hi, cnt):
                continue

        if l_size > 1:
            stack.append((lo, ppos, bad, leftmost))
        if r_size > 1:
            stack.append((ppos + 1, hi, bad, False))
    return a, cnt[0]


def gen_regimes(seed):
    rng = random.Random(seed)
    rand = [rng.randint(0, 1_000_000) for _ in range(N_ITEMS)]
    near = list(range(N_ITEMS))
    for _ in range(N_ITEMS // 40):
        i, j = rng.randrange(N_ITEMS), rng.randrange(N_ITEMS)
        near[i], near[j] = near[j], near[i]
    half = N_ITEMS // 2
    pipe = list(range(half)) + list(range(half, 0, -1))
    # tiny seed perturbation so paired t-test has non-zero variance if needed
    for _ in range(10):
        i, j = rng.randrange(N_ITEMS), rng.randrange(N_ITEMS)
        pipe[i], pipe[j] = pipe[j], pipe[i]
    dups = [rng.randint(0, 15) for _ in range(N_ITEMS)]
    return {"Random": rand, "NearlySorted": near, "PipeOrgan": pipe, "ManyDups(16)": dups}


def paired_t_df11(xs, ys):
    ds = [x - y for x, y in zip(xs, ys)]
    mean_d = statistics.mean(ds)
    var_d = statistics.variance(ds)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": None, "significant": abs(mean_d) > 1e-12, "note": "deterministic"}
    t_stat = mean_d / math.sqrt(var_d / len(ds))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "note": "paired_t"}


def run_experiment():
    algos = {"PDQSort": pdqsort, "Introsort": introsort, "Mergesort": mergesort, "Heapsort": heapsort}
    r_names = ["Random", "NearlySorted", "PipeOrgan", "ManyDups(16)"]
    cmps = {r: {a: [] for a in algos} for r in r_names}
    ms = {r: {a: [] for a in algos} for r in r_names}

    for seed in SEEDS:
        regs = gen_regimes(seed)
        for r, arr in regs.items():
            expected = sorted(arr)
            for aname, fn in algos.items():
                t0 = time.perf_counter()
                out, c = fn(arr)
                dt = (time.perf_counter() - t0) * 1e3
                assert out == expected, f"Sort correctness failed: {aname} on {r}"
                cmps[r][aname].append(c)
                ms[r][aname].append(dt)

    summary = {
        r: {
            a: {
                "cmp_mean": statistics.mean(cmps[r][a]),
                "cmp_sd": statistics.stdev(cmps[r][a]),
                "ms_mean": statistics.mean(ms[r][a]),
                "ms_sd": statistics.stdev(ms[r][a]),
            }
            for a in algos
        }
        for r in r_names
    }
    tests = {
        "dups_ms_pdq_vs_intro": paired_t_df11(ms["ManyDups(16)"]["PDQSort"], ms["ManyDups(16)"]["Introsort"]),
        "near_cmp_pdq_vs_intro": paired_t_df11(cmps["NearlySorted"]["PDQSort"], cmps["NearlySorted"]["Introsort"]),
        "rand_ms_pdq_vs_intro": paired_t_df11(ms["Random"]["PDQSort"], ms["Random"]["Introsort"]),
        "rand_cmp_pdq_vs_heap": paired_t_df11(cmps["Random"]["PDQSort"], cmps["Random"]["Heapsort"]),
    }

    beats_dups = tests["dups_ms_pdq_vs_intro"]["significant"] and tests["dups_ms_pdq_vs_intro"]["mean_diff"] < 0
    beats_heap_rand = tests["rand_cmp_pdq_vs_heap"]["significant"] and tests["rand_cmp_pdq_vs_heap"]["mean_diff"] < 0
    slower_rand = tests["rand_ms_pdq_vs_intro"]["significant"] and tests["rand_ms_pdq_vs_intro"]["mean_diff"] > 0

    if beats_dups and beats_heap_rand and not slower_rand:
        verdict = "成立"
    elif beats_dups and beats_heap_rand:
        verdict = "有条件成立"
    elif beats_dups or beats_heap_rand:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P15_PDQSort_vs_Classic_Sorts",
        "seeds": SEEDS,
        "n_items": N_ITEMS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    a_list = list(algos.keys())
    colors = ["#2563eb", "#0891b2", "#16a34a", "#dc2626"]
    x = range(len(r_names))
    wb = 0.19

    for idx, a in enumerate(a_list):
        vals = [summary[r][a]["cmp_mean"] / 1000.0 for r in r_names]
        axes[0].bar([xi + (idx - 1.5) * wb for xi in x], vals, width=wb, label=a, color=colors[idx])
    axes[0].set_xticks(list(x))
    axes[0].set_xticklabels(r_names, fontsize=8)
    axes[0].set_ylabel("Comparisons (thousands)")
    axes[0].set_title("Comparison Count Across Regimes")
    axes[0].legend(fontsize=7.5)
    axes[0].grid(axis="y", alpha=0.3)

    for idx, a in enumerate(a_list):
        vals = [summary[r][a]["ms_mean"] for r in r_names]
        axes[1].bar([xi + (idx - 1.5) * wb for xi in x], vals, width=wb, label=a, color=colors[idx])
    axes[1].set_xticks(list(x))
    axes[1].set_xticklabels(r_names, fontsize=8)
    axes[1].set_ylabel("Wall Time (ms, N=3000)")
    axes[1].set_title("Runtime Across Regimes")
    axes[1].grid(axis="y", alpha=0.3)

    # Panel 3: Speedup of PDQSort relative to Introsort
    speedups = [summary[r]["Introsort"]["ms_mean"] / summary[r]["PDQSort"]["ms_mean"] for r in r_names]
    axes[2].bar(r_names, speedups, color=["#2563eb" if s >= 1.0 else "#dc2626" for s in speedups], alpha=0.88)
    axes[2].axhline(1.0, color="#334155", linestyle="--", linewidth=1.2)
    axes[2].set_ylabel("Speedup (Introsort / PDQSort)")
    axes[2].set_title("PDQSort Speedup vs Introsort (>1 faster)")
    axes[2].tick_params(axis="x", labelsize=8)
    axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P15: PDQSort vs Introsort / Mergesort / Heapsort (12 seeds) | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P15 DONE | Verdict={verdict}")
    for r in r_names:
        print(f"  [{r:12s}] " + " | ".join(f"{a}:{summary[r][a]['cmp_mean']/1e3:.1f}k/{summary[r][a]['ms_mean']:.2f}ms" for a in a_list))


if __name__ == "__main__":
    run_experiment()
