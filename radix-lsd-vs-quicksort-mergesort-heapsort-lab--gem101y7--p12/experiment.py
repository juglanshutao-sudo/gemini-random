#!/usr/bin/env python3
"""Batch 101 P12 (V3): LSD Radix Sort (base-256) vs Pure-Python Quicksort, Mergesort, Heapsort & C Timsort (12-seed Lab)."""
import json, math, random, statistics, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10121, 10133))
SIZES = [2000, 8000, 20000]
T_CRIT = 2.201

def radix_lsd_256(arr):
    a = list(arr)
    for x in a:
        if x < 0 or x >= (1 << 32):
            raise ValueError(f"radix_lsd_256 requires 32-bit unsigned ints, got {x}")
    for shift in (0, 8, 16, 24):
        buckets = [[] for _ in range(256)]
        for x in a:
            buckets[(x >> shift) & 0xFF].append(x)
        a = [x for b in buckets for x in b]
    return a

def quicksort_iter(arr):
    a = list(arr)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi: continue
        mid = (lo + hi) // 2
        if a[lo] > a[mid]: a[lo], a[mid] = a[mid], a[lo]
        if a[lo] > a[hi]: a[lo], a[hi] = a[hi], a[lo]
        if a[mid] > a[hi]: a[mid], a[hi] = a[hi], a[mid]
        pivot = a[mid]
        i, j = lo, hi
        while i <= j:
            while a[i] < pivot: i += 1
            while a[j] > pivot: j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i += 1; j -= 1
        if lo < j: stack.append((lo, j))
        if i < hi: stack.append((i, hi))
    return a

def mergesort(arr):
    n = len(arr)
    if n <= 1: return list(arr)
    mid = n // 2
    L = mergesort(arr[:mid]); R = mergesort(arr[mid:])
    out = []; i = j = 0; nl = len(L); nr = len(R)
    while i < nl and j < nr:
        if L[i] <= R[j]: out.append(L[i]); i += 1
        else: out.append(R[j]); j += 1
    if i < nl: out.extend(L[i:])
    if j < nr: out.extend(R[j:])
    return out

def heapsort(arr):
    a = list(arr)
    n = len(a)
    def sift(start, end):
        root = start
        while True:
            child = 2 * root + 1
            if child > end: break
            if child + 1 <= end and a[child] < a[child + 1]: child += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]; root = child
            else: break
    for s in range((n - 2) // 2, -1, -1): sift(s, n - 1)
    for end in range(n - 1, 0, -1):
        a[end], a[0] = a[0], a[end]; sift(0, end - 1)
    return a

ALGOS = {"radix_lsd": radix_lsd_256, "quicksort": quicksort_iter, "mergesort": mergesort, "heapsort": heapsort, "c_timsort": sorted}

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs); md = sum(diffs) / n
    sd = math.sqrt(sum((d - md) ** 2 for d in diffs) / (n - 1))
    if sd == 0.0:
        return md, 0.0, (float("inf") if md > 0 else float("-inf") if md < 0 else 0.0)
    return md, sd, md / (sd / math.sqrt(n))

def main():
    out_dir = Path(__file__).resolve().parent
    raw = {str(n): {k: [] for k in ALGOS} for n in SIZES}
    for n in SIZES:
        for seed in SEEDS:
            rng = random.Random(seed * 1000 + n)
            data = [rng.getrandbits(32) for _ in range(n)]
            ref = sorted(data)
            for name, fn in ALGOS.items():
                t0 = time.perf_counter()
                out = fn(data)
                ms = (time.perf_counter() - t0) * 1000.0
                assert out == ref, f"{name} incorrect sort!"
                raw[str(n)][name].append(ms)

    summary = {}
    for n in SIZES:
        k = str(n)
        summary[k] = {name: statistics.mean(raw[k][name]) for name in ALGOS}
        summary[k]["sd"] = {name: statistics.stdev(raw[k][name]) for name in ALGOS}
        for base in ("quicksort", "mergesort", "heapsort", "c_timsort"):
            summary[k][f"speedup_vs_{base}"] = summary[k][base] / summary[k]["radix_lsd"]
            summary[k][f"t_vs_{base}"] = paired_t(raw[k][base], raw[k]["radix_lsd"])[2]
            if base != "c_timsort":
                # Direct one-sided test of H0: T_base - 2 * T_radix <= 0
                summary[k][f"t_2x_vs_{base}"] = paired_t(raw[k][base], [2.0 * x for x in raw[k]["radix_lsd"]])[2]

    s20 = summary["20000"]
    pure_py_2x = (
        min(s20["speedup_vs_quicksort"], s20["speedup_vs_mergesort"], s20["speedup_vs_heapsort"]) >= 2.0
        and min(s20["t_2x_vs_quicksort"], s20["t_2x_vs_mergesort"], s20["t_2x_vs_heapsort"]) > T_CRIT
    )
    beats_c_timsort = s20["speedup_vs_c_timsort"] > 1.0 and s20["t_vs_c_timsort"] > T_CRIT
    if pure_py_2x and beats_c_timsort:
        verdict = "成立"
    elif pure_py_2x and not beats_c_timsort:
        verdict = "有条件成立"
    elif min(s20["t_vs_quicksort"], s20["t_vs_mergesort"], s20["t_vs_heapsort"]) > T_CRIT:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "batch": "20270102-gem-101y7", "project": "P12", "seeds": SEEDS, "sizes": SIZES,
        "t_crit_df11_005": T_CRIT, "pure_py_2x_pass": pure_py_2x, "beats_c_timsort": beats_c_timsort,
        "verdict": verdict, "summary": summary,
        "per_seed_ms": {str(n): {k: [round(v, 4) for v in raw[str(n)][k]] for k in ALGOS} for n in SIZES},
    }
    (out_dir / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    colors = {"radix_lsd": "#10b981", "quicksort": "#3b82f6", "mergesort": "#f59e0b", "heapsort": "#ef4444", "c_timsort": "#64748b"}
    labels = {"radix_lsd": "LSD Radix (Py)", "quicksort": "Quicksort (Py)", "mergesort": "Mergesort (Py)", "heapsort": "Heapsort (Py)", "c_timsort": "Timsort (C built-in)"}
    for name in ALGOS:
        ax1.errorbar(SIZES, [summary[str(n)][name] for n in SIZES],
                     yerr=[summary[str(n)]["sd"][name] for n in SIZES],
                     marker="o", capsize=3, lw=2.0, color=colors[name], label=labels[name])
    ax1.set_title("Sort Runtime vs N (32-bit uint, 12 Seeds ±SD)")
    ax1.set_xlabel("Array Size N"); ax1.set_ylabel("Mean Runtime (ms)"); ax1.grid(True, alpha=0.3); ax1.legend(fontsize=8)
    bars = [s20["speedup_vs_quicksort"], s20["speedup_vs_mergesort"], s20["speedup_vs_heapsort"], s20["speedup_vs_c_timsort"]]
    ax2.bar(["vs Quick(Py)", "vs Merge(Py)", "vs Heap(Py)", "vs Timsort(C)"], bars, color=["#3b82f6", "#f59e0b", "#ef4444", "#64748b"])
    ax2.axhline(2.0, color="#111827", ls="--", lw=1.2, label="2.0x Target")
    ax2.axhline(1.0, color="#94a3b8", ls=":", lw=1.2, label="1.0x Parity")
    ax2.set_title("LSD Radix Sort Speedup at N=20,000"); ax2.set_ylabel("Speedup Ratio (×)"); ax2.grid(True, axis="y", alpha=0.3); ax2.legend(fontsize=8)
    fig.suptitle(f"P12 LSD Radix Sort vs Comparison Sorts — Verdict: {'Supported' if verdict=='成立' else 'Conditionally Supported' if verdict=='有条件成立' else 'Falsified'}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    print(f"P12 V3 DONE verdict={verdict} speedups@20k=(Q:{s20['speedup_vs_quicksort']:.2f}x, M:{s20['speedup_vs_mergesort']:.2f}x, H:{s20['speedup_vs_heapsort']:.2f}x, C-Timsort:{s20['speedup_vs_c_timsort']:.2f}x)")

if __name__ == "__main__":
    main()
