#!/usr/bin/env python3
"""P12 Exploratory Lab: American Flag Sort vs LSD Radix / 3-Way Quicksort / Mergesort (12 seeds)."""
import json, math, random, statistics, time, tracemalloc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT = 2.201  # df=11, two-tailed alpha=0.05
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    t_val = mean_d / (sd_d / math.sqrt(n)) if sd_d > 1e-12 else (999.0 if mean_d > 1e-12 else -999.0 if mean_d < -1e-12 else 0.0)
    return mean_d, sd_d, t_val

def insertion_sort(a, lo, hi):
    for i in range(lo + 1, hi):
        v = a[i]
        j = i - 1
        while j >= lo and a[j] > v:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = v

def american_flag_sort(a):
    # In-place MSD radix sort (base 256, 4 bytes for 32-bit unsigned ints)
    def sort_range(lo, hi, shift):
        if hi - lo <= 24:
            insertion_sort(a, lo, hi)
            return
        counts = [0] * 256
        for i in range(lo, hi):
            counts[(a[i] >> shift) & 0xFF] += 1
        offsets = [0] * 256
        next_pos = [0] * 256
        acc = lo
        for b in range(256):
            offsets[b] = acc
            next_pos[b] = acc
            acc += counts[b]
        ends = [offsets[b] + counts[b] for b in range(256)]
        for b in range(256):
            while next_pos[b] < ends[b]:
                val = a[next_pos[b]]
                dst = (val >> shift) & 0xFF
                if dst == b:
                    next_pos[b] += 1
                else:
                    a[next_pos[b]], a[next_pos[dst]] = a[next_pos[dst]], val
                    next_pos[dst] += 1
        if shift > 0:
            for b in range(256):
                if counts[b] > 1:
                    sort_range(offsets[b], ends[b], shift - 8)
    sort_range(0, len(a), 24)
    return a

def lsd_radix_sort(a):
    n = len(a)
    buf = [0] * n
    src, dst = a, buf
    for shift in (0, 8, 16, 24):
        counts = [0] * 256
        for v in src:
            counts[(v >> shift) & 0xFF] += 1
        acc = 0
        for b in range(256):
            c = counts[b]
            counts[b] = acc
            acc += c
        for v in src:
            b = (v >> shift) & 0xFF
            dst[counts[b]] = v
            counts[b] += 1
        src, dst = dst, src
    return src

def quicksort_3way(a):
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo <= 16:
            insertion_sort(a, lo, hi + 1)
            continue
        mid = (lo + hi) >> 1
        pivot = a[mid]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1; i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        if lt - 1 > lo: stack.append((lo, lt - 1))
        if gt + 1 < hi: stack.append((gt + 1, hi))
    return a

def mergesort(a):
    n = len(a)
    if n <= 1: return a
    buf = [0] * n
    width = 16
    for lo in range(0, n, width):
        insertion_sort(a, lo, min(lo + width, n))
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                if a[i] <= a[j]:
                    buf[k] = a[i]; i += 1
                else:
                    buf[k] = a[j]; j += 1
                k += 1
            while i < mid: buf[k] = a[i]; i += 1; k += 1
            while j < hi: buf[k] = a[j]; j += 1; k += 1
            a[lo:hi] = buf[lo:hi]
        width *= 2
    return a

def bench(fn, data):
    # Decouple clean wall-clock timing from tracemalloc instrumentation overhead
    arr_t = data[:]
    t0 = time.perf_counter()
    res_t = fn(arr_t)
    dt = (time.perf_counter() - t0) * 1000.0
    expected = sorted(data)
    assert res_t == expected, f"{fn.__name__} failed sort correctness!"

    arr_m = data[:]
    tracemalloc.start()
    res_m = fn(arr_m)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert res_m == expected, f"{fn.__name__} failed sort correctness (mem pass)!"
    return dt, peak / 1024.0

def main():
    seeds = list(range(201, 213))
    N = 6000
    algos = [("AmericanFlag", american_flag_sort), ("LSDRadix", lsd_radix_sort), ("3WayQSort", quicksort_3way), ("Mergesort", mergesort)]
    times = {k: [] for k, _ in algos}
    mems = {k: [] for k, _ in algos}
    for s in seeds:
        rng = random.Random(s)
        data = [rng.getrandbits(32) for _ in range(N)]
        for name, fn in algos:
            dt, pk = bench(fn, data)
            times[name].append(dt)
            mems[name].append(pk)

    summary = {}
    for name, _ in algos:
        summary[name] = {
            "time_ms_mean": round(statistics.mean(times[name]), 3),
            "time_ms_sd": round(statistics.stdev(times[name]), 3),
            "peak_kb_mean": round(statistics.mean(mems[name]), 2),
            "peak_kb_sd": round(statistics.stdev(mems[name]), 2),
        }
    paired = {}
    for base in ("LSDRadix", "3WayQSort", "Mergesort"):
        md_t, sd_t, tv_t = paired_t(times["AmericanFlag"], times[base])
        md_m, sd_m, tv_m = paired_t(mems["AmericanFlag"], mems[base])
        paired[base] = {
            "time_diff_ms": round(md_t, 3), "time_sd_d": round(sd_t, 3), "time_t": round(tv_t, 3), "faster_sig": (md_t < 0 and abs(tv_t) > T_CRIT),
            "mem_diff_kb": round(md_m, 2), "mem_sd_d": round(sd_m, 2), "mem_t": round(tv_m, 3), "lower_mem_sig": (md_m < 0 and abs(tv_m) > T_CRIT),
        }

    faster_than_cmp = paired["3WayQSort"]["faster_sig"] and paired["Mergesort"]["faster_sig"]
    lower_mem_than_lsd = paired["LSDRadix"]["lower_mem_sig"]
    faster_than_lsd = paired["LSDRadix"]["faster_sig"]
    if faster_than_cmp and lower_mem_than_lsd and faster_than_lsd:
        verdict = "成立"
    elif (faster_than_cmp and lower_mem_than_lsd) or faster_than_cmp or lower_mem_than_lsd:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    with open("results.json", "w", encoding="utf-8") as fh:
        json.dump({"seeds": seeds, "N": N, "t_crit": T_CRIT, "verdict": verdict, "summary": summary, "paired_vs_AmericanFlag": paired}, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5), dpi=140)
    names = [k for k, _ in algos]
    colors = ["#2563eb", "#10b981", "#f97316", "#8b5cf6"]
    t_means = [summary[k]["time_ms_mean"] for k in names]
    t_sds = [summary[k]["time_ms_sd"] for k in names]
    t_ymax = max(m + s for m, s in zip(t_means, t_sds)) * 1.22
    b1 = axes[0].bar(names, t_means, yerr=t_sds, capsize=4, color=colors, alpha=0.9)
    axes[0].set_title(f"Clean Runtime (N={N}, 12 Seeds, ±1 SD)", fontsize=10, fontweight="bold")
    axes[0].set_ylabel("Time (ms, lower is better)")
    axes[0].set_ylim(0, t_ymax)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    for b, v, s in zip(b1, t_means, t_sds):
        axes[0].text(b.get_x()+b.get_width()/2, v + s + t_ymax*0.03, f"{v:.1f}ms", ha="center", va="bottom", fontsize=8.5)

    m_means = [summary[k]["peak_kb_mean"] for k in names]
    m_sds = [summary[k]["peak_kb_sd"] for k in names]
    m_ymax = max(m + s for m, s in zip(m_means, m_sds)) * 1.22
    b2 = axes[1].bar(names, m_means, yerr=m_sds, capsize=4, color=colors, alpha=0.9)
    axes[1].set_title("Peak Auxiliary Memory (KB, ±1 SD)", fontsize=10, fontweight="bold")
    axes[1].set_ylabel("Peak Traced Memory (KB, lower is better)")
    axes[1].set_ylim(0, m_ymax)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    for b, v, s in zip(b2, m_means, m_sds):
        axes[1].text(b.get_x()+b.get_width()/2, v + s + m_ymax*0.03, f"{v:.1f}KB", ha="center", va="bottom", fontsize=8.5)

    fig.suptitle(f"P12: American Flag Sort vs LSD Radix / 3-Way QSort / Mergesort — Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig("benchmark_plot.png", dpi=140)
    print(f"P12 DONE verdict={verdict} AF={summary['AmericanFlag']['time_ms_mean']}ms/{summary['AmericanFlag']['peak_kb_mean']}KB LSD={summary['LSDRadix']['time_ms_mean']}ms/{summary['LSDRadix']['peak_kb_mean']}KB Q3={summary['3WayQSort']['time_ms_mean']}ms MS={summary['Mergesort']['time_ms_mean']}ms")

if __name__ == "__main__":
    main()
