#!/usr/bin/env python3
"""Exploratory Lab P11: 32-bit Integer Sorting — LSD Radix Sort (base-256) vs 3-Way Quicksort vs MergeSort vs HeapSort."""
import argparse, json, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def lsd_radix_sort(arr):
    a = list(arr)
    n = len(a)
    if n <= 1:
        if n == 1 and not (0 <= a[0] < (1 << 32)):
            raise ValueError('lsd_radix_sort requires unsigned 32-bit integers')
        return a, 0
    if min(a) < 0 or max(a) >= (1 << 32):
        raise ValueError('lsd_radix_sort requires unsigned 32-bit integers')
    ops = 0
    buf = [0] * n
    for shift in (0, 8, 16, 24):
        cnt = [0] * 256
        for x in a:
            cnt[(x >> shift) & 0xFF] += 1
        ops += n
        total = 0
        for i in range(256):
            c = cnt[i]
            cnt[i] = total
            total += c
        for x in a:
            b = (x >> shift) & 0xFF
            buf[cnt[b]] = x
            cnt[b] += 1
        ops += n
        a, buf = buf, a
    return a, ops

def quicksort_3way(arr):
    a = list(arr)
    ops = 0
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        mid = (lo + hi) // 2
        a[lo], a[mid] = a[mid], a[lo]
        pivot = a[lo]
        lt, i, gt = lo, lo + 1, hi
        while i <= gt:
            ops += 1
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        if lt - 1 - lo > hi - (gt + 1):
            stack.append((lo, lt - 1))
            stack.append((gt + 1, hi))
        else:
            stack.append((gt + 1, hi))
            stack.append((lo, lt - 1))
    return a, ops

def mergesort(arr):
    a = list(arr)
    n = len(a)
    ops = 0
    buf = [0] * n
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                ops += 1
                if a[i] <= a[j]:
                    buf[k] = a[i]; i += 1
                else:
                    buf[k] = a[j]; j += 1
                k += 1
            while i < mid:
                buf[k] = a[i]; i += 1; k += 1; ops += 1
            while j < hi:
                buf[k] = a[j]; j += 1; k += 1; ops += 1
        a, buf = buf, a
        width *= 2
    return a, ops

def heapsort(arr):
    a = list(arr)
    n = len(a)
    ops = 0
    def sift(start, end):
        nonlocal ops
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            ops += 1
            if child + 1 <= end and a[child] < a[child + 1]:
                child += 1
            ops += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break
    for start in range((n - 2) // 2, -1, -1):
        sift(start, n - 1)
    for end in range(n - 1, 0, -1):
        a[end], a[0] = a[0], a[end]
        sift(0, end - 1)
    return a, ops

ALGOS = {
    "LSD_Radix_256": lsd_radix_sort,
    "QuickSort_3Way": quicksort_3way,
    "MergeSort": mergesort,
    "HeapSort": heapsort,
}

def run_self_test():
    rng = random.Random(1911)
    for arr in [[], [42], [5, 1, 5, 2, 0, 2**32 - 1], [rng.getrandbits(32) for _ in range(500)], [rng.choice([1, 7, 99]) for _ in range(500)]]:
        exp = sorted(arr)
        for name, fn in ALGOS.items():
            got, _ = fn(arr)
            assert got == exp, f"{name} mismatch!"
    print(json.dumps({"self_test": "PASS", "algos": list(ALGOS.keys())}))

def run_benchmark(seeds=12):
    out = {"seeds": seeds, "summary": {}, "derived": {}}
    scenarios = {
        "uniform_u32": lambda rng: [rng.getrandbits(32) for _ in range(4000)],
        "few_unique_keys": lambda rng: [rng.choice([11, 2048, 65537, 999999, 10**7, 2**24, 2**30, 2**32 - 1]) for _ in range(4000)],
    }
    for sname, gen in scenarios.items():
        acc = {k: {"ms": [], "ops": []} for k in ALGOS}
        for s in range(seeds):
            data = gen(random.Random(20261911 + s * 31))
            exp = sorted(data)
            for name, fn in ALGOS.items():
                t0 = time.perf_counter()
                got, ops = fn(data)
                dt = (time.perf_counter() - t0) * 1000.0
                assert got == exp
                acc[name]["ms"].append(dt)
                acc[name]["ops"].append(ops)
        out["summary"][sname] = {
            k: {
                "mean_ms": round(sum(v["ms"]) / seeds, 3),
                "mean_ops": round(sum(v["ops"]) / seeds, 1),
            }
            for k, v in acc.items()
        }
    u = out["summary"]["uniform_u32"]
    f = out["summary"]["few_unique_keys"]
    out["derived"] = {
        "h1_uniform_radix_vs_merge_ops_pct": round(100.0 * u["LSD_Radix_256"]["mean_ops"] / u["MergeSort"]["mean_ops"], 2),
        "h1_uniform_radix_vs_merge_speedup_x": round(u["MergeSort"]["mean_ms"] / u["LSD_Radix_256"]["mean_ms"], 2),
        "h2_few_3way_vs_merge_ops_pct": round(100.0 * f["QuickSort_3Way"]["mean_ops"] / f["MergeSort"]["mean_ops"], 2),
        "h2_few_3way_vs_radix_speedup_x": round(f["LSD_Radix_256"]["mean_ms"] / f["QuickSort_3Way"]["mean_ms"], 2),
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as fp:
        json.dump(out, fp, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    names = list(ALGOS.keys())
    colors = ["#0284c7", "#10b981", "#f59e0b", "#ef4444"]
    for ax, (sname, title) in zip(axes, [("uniform_u32", "Uniform 32-bit Keys (N=4000)"), ("few_unique_keys", "Few Unique Keys (8 distinct, N=4000)")]):
        vals = [out["summary"][sname][n]["mean_ms"] for n in names]
        bars = ax.bar(names, vals, color=colors, width=0.58)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean Wall-Clock Time (ms)")
        ax.set_ylim(0, max(vals) * 1.24)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="x", rotation=15, labelsize=9)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.03, f"{v:.2f}ms", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle("32-bit Integer Sorting Benchmark (12 Seeds): LSD Radix vs 3-Way QuickSort vs Merge vs Heap", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close(fig)
    print(json.dumps(out["derived"], indent=2))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
        run_benchmark(12)
