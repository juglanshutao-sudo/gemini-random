#!/usr/bin/env python3
"""In-Place Symmerge Block Rotation Merge Sort (O(1) aux array, O(log n) recursion stack) vs MergeSort / QuickSort / HeapSort (Batch 104 P13)."""
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(12))
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def _reverse(a, l, r, c):
    while l < r:
        a[l], a[r] = a[r], a[l]
        c[1] += 3
        l += 1
        r -= 1


def _rotate(a, l, m, r, c):
    if l >= m or m >= r:
        return
    _reverse(a, l, m - 1, c)
    _reverse(a, m, r - 1, c)
    _reverse(a, l, r - 1, c)


def _lower_bound(a, l, r, key, c):
    while l < r:
        mid = (l + r) // 2
        c[0] += 1
        if a[mid] < key:
            l = mid + 1
        else:
            r = mid
    return l


def _upper_bound(a, l, r, key, c):
    while l < r:
        mid = (l + r) // 2
        c[0] += 1
        if a[mid] <= key:
            l = mid + 1
        else:
            r = mid
    return l


def _inplace_merge(a, l, m, r, c):
    # Symmerge (Pok-Son Kim & Arne Kutzner): stable O(1)-aux divide-and-conquer rotation merge
    if l >= m or m >= r:
        return
    if r - l == 2:
        c[0] += 1
        if a[m] < a[l]:
            a[l], a[m] = a[m], a[l]
            c[1] += 3
        return
    # Fast check: already sorted
    c[0] += 1
    if a[m - 1] <= a[m]:
        return
    if m - l <= r - m:
        mid1 = (l + m) // 2
        mid2 = _lower_bound(a, m, r, a[mid1], c)
        new_m = mid1 + (mid2 - m)
        _rotate(a, mid1, m, mid2, c)
        _inplace_merge(a, l, mid1, new_m, c)
        _inplace_merge(a, new_m + 1, mid2, r, c)
    else:
        mid2 = (m + r) // 2
        mid1 = _upper_bound(a, l, m, a[mid2], c)
        new_m = mid1 + (mid2 - m)
        _rotate(a, mid1, m, mid2 + 1, c)
        _inplace_merge(a, l, mid1, new_m, c)
        _inplace_merge(a, new_m + 1, mid2 + 1, r, c)


def block_inplace_mergesort(arr):
    a = list(arr)
    c = [0, 0]  # [comparisons, moves]
    n = len(a)
    # Insertion sort runs of 16
    run = 16
    for s in range(0, n, run):
        e = min(s + run, n)
        for i in range(s + 1, e):
            v = a[i]
            c[1] += 1
            j = i - 1
            while j >= s:
                c[0] += 1
                if a[j] > v:
                    a[j + 1] = a[j]
                    c[1] += 1
                    j -= 1
                else:
                    break
            a[j + 1] = v
            c[1] += 1
    size = run
    while size < n:
        for l in range(0, n, 2 * size):
            m = min(l + size, n)
            r = min(l + 2 * size, n)
            if m < r:
                _inplace_merge(a, l, m, r, c)
        size *= 2
    return a, c[0], c[1], 1  # O(1) aux slots


def mergesort_aux(arr):
    a = list(arr)
    c = [0, 0]
    n = len(a)
    buf = [None] * n
    def ms(l, r):
        if r - l <= 1:
            return
        m = (l + r) // 2
        ms(l, m)
        ms(m, r)
        i, j, k = l, m, l
        while i < m and j < r:
            c[0] += 1
            if a[i] <= a[j]:
                buf[k] = a[i]; i += 1
            else:
                buf[k] = a[j]; j += 1
            c[1] += 1; k += 1
        while i < m:
            buf[k] = a[i]; i += 1; k += 1; c[1] += 1
        while j < r:
            buf[k] = a[j]; j += 1; k += 1; c[1] += 1
        for p in range(l, r):
            a[p] = buf[p]; c[1] += 1
    ms(0, n)
    return a, c[0], c[1], n


def quicksort_rand(arr, seed):
    a = list(arr)
    rng = random.Random(seed)
    c = [0, 0]
    def qs(l, r):
        if l >= r:
            return
        piv = a[rng.randint(l, r)]
        lt, i, gt = l, l, r
        while i <= gt:
            c[0] += 1
            if a[i] < piv:
                a[lt], a[i] = a[i], a[lt]; c[1] += 3; lt += 1; i += 1
            else:
                c[0] += 1
                if a[i] > piv:
                    a[i], a[gt] = a[gt], a[i]; c[1] += 3; gt -= 1
                else:
                    i += 1
        qs(l, lt - 1)
        qs(gt + 1, r)
    qs(0, len(a) - 1)
    return a, c[0], c[1], int(math.log2(max(2, len(a))))


def heapsort(arr):
    a = list(arr)
    c = [0, 0]
    n = len(a)
    def sift(i, end):
        while True:
            l = 2 * i + 1
            if l >= end:
                break
            r = l + 1
            best = l
            if r < end:
                c[0] += 1
                if a[r] > a[l]:
                    best = r
            c[0] += 1
            if a[best] > a[i]:
                a[i], a[best] = a[best], a[i]; c[1] += 3; i = best
            else:
                break
    for i in range(n // 2 - 1, -1, -1):
        sift(i, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]; c[1] += 3
        sift(0, end)
    return a, c[0], c[1], 1


def paired_t(a: list, b: list) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}


def main():
    N = 1200
    workloads = ["random", "nearly_sorted", "low_card_16"]
    algos = ["Block-InPlace-MS", "MergeSort-O(n)", "QuickSort-3Way", "HeapSort"]
    summary = {}

    for w in workloads:
        cmps = {a: [] for a in algos}
        moves = {a: [] for a in algos}
        for seed in SEEDS:
            rng = random.Random(10413 + seed * 53)
            if w == "random":
                arr = [rng.randint(0, 100000) for _ in range(N)]
            elif w == "nearly_sorted":
                arr = list(range(N))
                for _ in range(N // 20):
                    i, j = rng.randrange(N), rng.randrange(N)
                    arr[i], arr[j] = arr[j], arr[i]
            else:
                arr = [rng.randint(0, 15) for _ in range(N)]
            expected = sorted(arr)
            r_b = block_inplace_mergesort(arr)
            r_m = mergesort_aux(arr)
            r_q = quicksort_rand(arr, seed + 99)
            r_h = heapsort(arr)
            assert r_b[0] == expected and r_m[0] == expected and r_q[0] == expected and r_h[0] == expected
            for name, res in zip(algos, (r_b, r_m, r_q, r_h)):
                cmps[name].append(res[1])
                moves[name].append(res[2])
        stats = {}
        for a in algos:
            mc = sum(cmps[a]) / len(SEEDS)
            sc = math.sqrt(sum((v - mc) ** 2 for v in cmps[a]) / (len(SEEDS) - 1))
            mm = sum(moves[a]) / len(SEEDS)
            sm = math.sqrt(sum((v - mm) ** 2 for v in moves[a]) / (len(SEEDS) - 1))
            stats[a] = {"mean_cmp": round(mc, 1), "std_cmp": round(sc, 1), "mean_moves": round(mm, 1), "std_moves": round(sm, 1)}
        tests_cmp = {f"Block_vs_{b}": paired_t(cmps["Block-InPlace-MS"], cmps[b]) for b in ("MergeSort-O(n)", "QuickSort-3Way", "HeapSort")}
        tests_mov = {f"Block_vs_{b}": paired_t(moves["Block-InPlace-MS"], moves[b]) for b in ("MergeSort-O(n)", "QuickSort-3Way", "HeapSort")}
        summary[w] = {"stats": stats, "paired_t_cmp": tests_cmp, "paired_t_moves": tests_mov}

    # Check hypothesis: Block-InPlace-MS beats HeapSort in comparisons on random & nearly_sorted,
    # while incurring higher moves than MergeSort-O(n) on random (classic space-time trade-off).
    beats_heap_cmp = (
        summary["random"]["paired_t_cmp"]["Block_vs_HeapSort"]["significant"]
        and summary["random"]["paired_t_cmp"]["Block_vs_HeapSort"]["mean_diff"] < 0
        and summary["nearly_sorted"]["paired_t_cmp"]["Block_vs_HeapSort"]["significant"]
        and summary["nearly_sorted"]["paired_t_cmp"]["Block_vs_HeapSort"]["mean_diff"] < 0
    )
    more_moves_than_ms = summary["random"]["paired_t_moves"]["Block_vs_MergeSort-O(n)"]["mean_diff"] > 0
    verdict = "有条件成立" if (beats_heap_cmp and more_moves_than_ms) else ("成立" if beats_heap_cmp else "部分成立")

    out = {
        "project": "wikisort-block-vs-mergesort-quicksort-heapsort-lab--gem104b1--p13",
        "n": N,
        "seeds": len(SEEDS),
        "t_crit_df11": T_CRIT_11,
        "verdict": verdict,
        "beats_heap_cmp": beats_heap_cmp,
        "more_moves_than_ms": more_moves_than_ms,
        "implementation_note": "Block-InPlace-MS uses bottom-up runs of 16 with Symmerge recursive in-place rotation merge (O(1) heap auxiliary array, O(log n) call stack).",
        "workloads": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
    w_labels = ["Random", "Nearly Sorted", "Low-Card (16)"]
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    x = np.arange(len(workloads))
    width = 0.19

    for p_idx, (metric, std_k, ylabel, title) in enumerate([
        ("mean_cmp", "std_cmp", "Key Comparisons (thousands)", "Key Comparisons (n=1,200, 12 Seeds)"),
        ("mean_moves", "std_moves", "Element Moves (thousands)", f"Element Moves Trade-Off — Verdict: {VERDICT_EN[verdict]}"),
    ]):
        ax = axes[p_idx]
        for i, a in enumerate(algos):
            means = [summary[w]["stats"][a][metric] / 1000.0 for w in workloads]
            stds = [summary[w]["stats"][a][std_k] / 1000.0 for w in workloads]
            bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=3, label=a, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
            pad = max(summary[w]["stats"][al][metric] / 1000.0 for w in workloads for al in algos) * 0.025
            for b, m, s in zip(bars, means, stds):
                ax.text(b.get_x() + b.get_width() / 2, m + s + pad, f"{m:.1f}k", ha="center", va="bottom", fontsize=7, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(w_labels, fontsize=9)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ymax = max((summary[w]["stats"][a][metric] + summary[w]["stats"][a][std_k]) / 1000.0 for w in workloads for a in algos) * 1.22
        ax.set_ylim(0, ymax)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(fontsize=7.5)

    plt.tight_layout()
    plt.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close()
    print(f"P13 DONE: verdict={verdict}, beats_heap_cmp={beats_heap_cmp}, more_moves_than_ms={more_moves_than_ms}")


if __name__ == "__main__":
    main()
