#!/usr/bin/env python3
"""12-seed reproducible benchmark: Bitonic Sort vs Quicksort vs MergeSort vs LSD Radix Sort."""
from __future__ import annotations
import json, math, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [7931 + i for i in range(12)]
N = 2048  # power of 2
T_CRIT = 2.201
VERDICT_EN = {"成立": "Confirmed", "有条件成立": "Conditional", "部分成立": "Partial", "已否证": "Falsified"}

def gen_arr(kind: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    if kind == "random_u24":
        return [rng.randrange(0, 1 << 24) for _ in range(N)]
    elif kind == "nearly_sorted":
        arr = list(range(N))
        for _ in range(N // 20):
            i, j = rng.randrange(N), rng.randrange(N)
            arr[i], arr[j] = arr[j], arr[i]
        return arr
    elif kind == "reverse_sorted":
        return list(range(N, 0, -1))
    return []

def bitonic_sort(arr: list[int]) -> tuple[list[int], int]:
    n = len(arr)
    assert n > 0 and (n & (n - 1)) == 0, f"bitonic_sort requires power-of-2 length, got {n}"
    a = arr[:]
    comps = 0
    k = 2
    while k <= n:
        j = k >> 1
        while j > 0:
            for i in range(n):
                ixj = i ^ j
                if ixj > i:
                    comps += 1
                    if (i & k) == 0:
                        if a[i] > a[ixj]:
                            a[i], a[ixj] = a[ixj], a[i]
                    else:
                        if a[i] < a[ixj]:
                            a[i], a[ixj] = a[ixj], a[i]
            j >>= 1
        k <<= 1
    return a, comps

def quicksort_3way(arr: list[int]) -> tuple[list[int], int]:
    a = arr[:]
    comps = 0
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        mid = (lo + hi) >> 1
        if a[mid] < a[lo]: a[lo], a[mid] = a[mid], a[lo]
        if a[hi] < a[lo]: a[lo], a[hi] = a[hi], a[lo]
        if a[mid] < a[hi]: a[mid], a[hi] = a[hi], a[mid]
        pivot = a[hi]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            comps += 1
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]; lt += 1; i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]; gt -= 1
            else:
                i += 1
        stack.append((lo, lt - 1))
        stack.append((gt + 1, hi))
    return a, comps

def mergesort(arr: list[int]) -> tuple[list[int], int]:
    a = arr[:]
    n = len(a)
    comps = 0
    width = 1
    buf = [0] * n
    while width < n:
        for i in range(0, n, 2 * width):
            l, m, r = i, min(i + width, n), min(i + 2 * width, n)
            p, q, k = l, m, l
            while p < m and q < r:
                comps += 1
                if a[p] <= a[q]:
                    buf[k] = a[p]; p += 1
                else:
                    buf[k] = a[q]; q += 1
                k += 1
            while p < m:
                buf[k] = a[p]; p += 1; k += 1
            while q < r:
                buf[k] = a[q]; q += 1; k += 1
        a, buf = buf, a
        width <<= 1
    return a, comps

def lsd_radix_sort(arr: list[int]) -> tuple[list[int], int]:
    if any(x < 0 or x >= (1 << 24) for x in arr):
        raise ValueError("lsd_radix_sort supports non-negative 24-bit unsigned integers [0, 2^24)")
    a = arr[:]
    ops = 0
    for shift in (0, 8, 16):
        buckets: list[list[int]] = [[] for _ in range(256)]
        for x in a:
            buckets[(x >> shift) & 255].append(x)
            ops += 1
        a = [x for b in buckets for x in b]
    return a, ops

def paired_t(xs: list[float], ys: list[float]) -> tuple[float, float | None, bool]:
    diffs = [x - y for x, y in zip(xs, ys)]
    m = sum(diffs) / len(diffs)
    var = sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)
    if var <= 1e-18:
        return m, None, True
    se = math.sqrt(var / len(diffs))
    return m, m / se, False

def main() -> None:
    workloads = ["random_u24", "nearly_sorted", "reverse_sorted"]
    summary = {}
    for wk in workloads:
        bt_ms, qs_ms, ms_ms, rx_ms = [], [], [], []
        bt_cmps, qs_cmps, ms_cmps = [], [], []
        for s in SEEDS:
            arr = gen_arr(wk, s)
            ref = sorted(arr)
            t0 = time.perf_counter(); o_bt, c_bt = bitonic_sort(arr); bt_ms.append((time.perf_counter()-t0)*1000)
            t0 = time.perf_counter(); o_qs, c_qs = quicksort_3way(arr); qs_ms.append((time.perf_counter()-t0)*1000)
            t0 = time.perf_counter(); o_ms, c_ms = mergesort(arr); ms_ms.append((time.perf_counter()-t0)*1000)
            t0 = time.perf_counter(); o_rx, _ = lsd_radix_sort(arr); rx_ms.append((time.perf_counter()-t0)*1000)
            assert o_bt == ref and o_qs == ref and o_ms == ref and o_rx == ref
            bt_cmps.append(c_bt); qs_cmps.append(c_qs); ms_cmps.append(c_ms)
        d_q, t_q, det_q = paired_t(bt_ms, qs_ms)
        d_m, t_m, _ = paired_t(bt_ms, ms_ms)
        d_r, t_r, _ = paired_t(bt_ms, rx_ms)
        faster_qs = (d_q < 0) if det_q else (d_q < 0 and t_q is not None and abs(t_q) > T_CRIT)
        summary[wk] = {
            "bitonic_ms": round(sum(bt_ms)/len(bt_ms), 3),
            "quicksort_ms": round(sum(qs_ms)/len(qs_ms), 3),
            "mergesort_ms": round(sum(ms_ms)/len(ms_ms), 3),
            "radix_ms": round(sum(rx_ms)/len(rx_ms), 3),
            "bitonic_comps_mean": round(sum(bt_cmps)/len(bt_cmps), 1),
            "quicksort_comps_mean": round(sum(qs_cmps)/len(qs_cmps), 1),
            "mergesort_comps_mean": round(sum(ms_cmps)/len(ms_cmps), 1),
            "t_bitonic_vs_qs": None if t_q is None else round(t_q, 3),
            "t_bitonic_vs_ms": None if t_m is None else round(t_m, 3),
            "t_bitonic_vs_radix": None if t_r is None else round(t_r, 3),
            "bitonic_faster_than_qs": faster_qs,
        }

    wins = sum(1 for wk in workloads if summary[wk]["bitonic_faster_than_qs"])
    verdict = "成立" if wins == 3 else ("部分成立" if wins >= 1 else "已否证")

    out = {"seeds": len(SEEDS), "n": N, "df": 11, "t_crit": T_CRIT, "verdict": verdict, "workloads": summary}
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, ax = plt.subplots(figsize=(8.4, 4.4), dpi=140)
    x = range(len(workloads)); w = 0.2
    ax.bar([i - 1.5*w for i in x], [summary[k]["bitonic_ms"] for k in workloads], width=w, label="Bitonic O(n log²n)", color="#ef4444")
    ax.bar([i - 0.5*w for i in x], [summary[k]["quicksort_ms"] for k in workloads], width=w, label="Quicksort-3Way", color="#0284c7")
    ax.bar([i + 0.5*w for i in x], [summary[k]["mergesort_ms"] for k in workloads], width=w, label="MergeSort", color="#10b981")
    ax.bar([i + 1.5*w for i in x], [summary[k]["radix_ms"] for k in workloads], width=w, label="LSD Radix-256", color="#f59e0b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(["Random u24", "Nearly Sorted", "Reverse Sorted"])
    ax.set_ylabel("Wall-Clock Runtime (ms, lower is better)")
    ax.set_title(f"P13: Bitonic vs Quicksort vs MergeSort vs Radix (N={N}, 12 seeds, verdict={VERDICT_EN[verdict]})")
    ax.legend(frameon=False, ncol=2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"))
    plt.close(fig)
    print(f"[PASS] P13 Bitonic verdict={verdict}: " + ", ".join(f"{k}(Bitonic={summary[k]['bitonic_ms']}ms vs QS={summary[k]['quicksort_ms']}ms vs Radix={summary[k]['radix_ms']}ms)" for k in workloads))

if __name__ == "__main__":
    main()
