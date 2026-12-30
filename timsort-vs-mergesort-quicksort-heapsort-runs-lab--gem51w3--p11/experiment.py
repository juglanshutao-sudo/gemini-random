#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 51 P11): Timsort (Natural Runs + Binary Insertion) vs Mergesort, Quicksort & Heapsort."""
import argparse, json, math, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5101, 5113))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))) if sd > 1e-15 else 0.0

def generate_array(regime, seed, n=4096):
    rng = np.random.default_rng(seed)
    if regime == "R1_Structured_Runs":
        # 16 alternating ascending/descending sorted runs
        cuts = np.sort(rng.choice(range(1, n), size=15, replace=False))
        bounds = [0] + cuts.tolist() + [n]
        base = rng.integers(0, 100000, size=n).tolist()
        for i in range(len(bounds) - 1):
            seg = sorted(base[bounds[i]:bounds[i+1]], reverse=(i % 2 == 1))
            base[bounds[i]:bounds[i+1]] = seg
        return base
    elif regime == "R2_Uniform_Random":
        return rng.integers(0, 100000, size=n).tolist()
    elif regime == "R3_Nearly_Sorted_95pct":
        arr = list(range(n))
        swaps = int(0.05 * n)
        for _ in range(swaps):
            i, j = int(rng.integers(0, n)), int(rng.integers(0, n))
            arr[i], arr[j] = arr[j], arr[i]
        return arr
    raise ValueError(regime)

def timsort_counted(arr):
    a = list(arr); n = len(a); cmps = 0
    MINRUN = 32
    def bin_ins(lo, hi, start):
        nonlocal cmps
        for i in range(start, hi):
            key = a[i]; l, r = lo, i
            while l < r:
                m = (l + r) >> 1
                cmps += 1
                if key < a[m]: r = m
                else: l = m + 1
            a[l+1:i+1] = a[l:i]
            a[l] = key
    def merge_runs(l1, n1, l2, n2):
        nonlocal cmps
        left = a[l1:l1+n1]; right = a[l2:l2+n2]
        i = j = 0; k = l1
        while i < n1 and j < n2:
            cmps += 1
            if left[i] <= right[j]: a[k] = left[i]; i += 1
            else: a[k] = right[j]; j += 1
            k += 1
        while i < n1: a[k] = left[i]; i += 1; k += 1
        while j < n2: a[k] = right[j]; j += 1; k += 1
    runs = []
    i = 0
    while i < n:
        lo = i; i += 1
        if i < n:
            cmps += 1
            if a[i] < a[lo]:
                while i < n - 1:
                    cmps += 1
                    if a[i + 1] < a[i]: i += 1
                    else: break
                i += 1
                a[lo:i] = a[lo:i][::-1]
            else:
                while i < n - 1:
                    cmps += 1
                    if a[i + 1] >= a[i]: i += 1
                    else: break
                i += 1
        run_len = i - lo
        if run_len < MINRUN:
            end = min(n, lo + MINRUN)
            bin_ins(lo, end, i)
            i = end
            run_len = i - lo
        runs.append((lo, run_len))
        while len(runs) >= 2:
            if len(runs) >= 3 and runs[-3][1] <= runs[-2][1] + runs[-1][1]:
                if runs[-3][1] < runs[-1][1]:
                    l1, n1 = runs[-3]; l2, n2 = runs[-2]
                    merge_runs(l1, n1, l2, n2)
                    runs[-3] = (l1, n1 + n2); runs.pop(-2)
                else:
                    l1, n1 = runs[-2]; l2, n2 = runs[-1]
                    merge_runs(l1, n1, l2, n2)
                    runs[-2] = (l1, n1 + n2); runs.pop()
            elif runs[-2][1] <= runs[-1][1]:
                l1, n1 = runs[-2]; l2, n2 = runs[-1]
                merge_runs(l1, n1, l2, n2)
                runs[-2] = (l1, n1 + n2); runs.pop()
            else:
                break
    while len(runs) > 1:
        l1, n1 = runs[-2]; l2, n2 = runs[-1]
        merge_runs(l1, n1, l2, n2)
        runs[-2] = (l1, n1 + n2); runs.pop()
    return a, cmps

def mergesort_counted(arr):
    a = list(arr); n = len(a); cmps = 0
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n); hi = min(lo + 2 * width, n)
            left = a[lo:mid]; right = a[mid:hi]
            i = j = 0; k = lo
            while i < len(left) and j < len(right):
                cmps += 1
                if left[i] <= right[j]: a[k] = left[i]; i += 1
                else: a[k] = right[j]; j += 1
                k += 1
            while i < len(left): a[k] = left[i]; i += 1; k += 1
            while j < len(right): a[k] = right[j]; j += 1; k += 1
        width *= 2
    return a, cmps

def quicksort_counted(arr):
    a = list(arr); cmps = 0
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo <= 0: continue
        mid = (lo + hi) >> 1
        # Median-of-3 pivot
        cmps += 1
        if a[mid] < a[lo]: a[lo], a[mid] = a[mid], a[lo]
        cmps += 1
        if a[hi] < a[lo]: a[lo], a[hi] = a[hi], a[lo]
        cmps += 1
        if a[hi] < a[mid]: a[mid], a[hi] = a[hi], a[mid]
        pivot = a[mid]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            cmps += 1
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]; lt += 1; i += 1
            else:
                cmps += 1
                if a[i] > pivot:
                    a[i], a[gt] = a[gt], a[i]; gt -= 1
                else:
                    i += 1
        if lt - 1 > lo: stack.append((lo, lt - 1))
        if gt + 1 < hi: stack.append((gt + 1, hi))
    return a, cmps

def heapsort_counted(arr):
    a = list(arr); n = len(a); cmps = 0
    def sift(root, end):
        nonlocal cmps
        while True:
            child = 2 * root + 1
            if child >= end: break
            if child + 1 < end:
                cmps += 1
                if a[child + 1] > a[child]: child += 1
            cmps += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]; root = child
            else: break
    for start in range(n // 2 - 1, -1, -1): sift(start, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]; sift(0, end)
    return a, cmps

def run_all():
    regimes = ["R1_Structured_Runs", "R2_Uniform_Random", "R3_Nearly_Sorted_95pct"]
    methods = {"Timsort": timsort_counted, "Mergesort": mergesort_counted, "Quicksort-3way": quicksort_counted, "Heapsort": heapsort_counted}
    summary = {}
    for reg in regimes:
        per_m = {m: {"cmps": [], "ms": []} for m in methods}
        for s in SEEDS:
            arr = generate_array(reg, s)
            expected = sorted(arr)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                out, c = fn(arr)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                assert out == expected, f"Sort mismatch in {m}"
                per_m[m]["cmps"].append(c); per_m[m]["ms"].append(dt_ms)
        summary[reg] = {m: {"mean_cmps": round(float(np.mean(v["cmps"])), 1), "std_cmps": round(float(np.std(v["cmps"], ddof=1)), 1), "mean_ms": round(float(np.mean(v["ms"])), 2), "raw": v["cmps"]} for m, v in per_m.items()}
        summary[reg]["t_tim_vs_merge"] = round(paired_t(per_m["Timsort"]["cmps"], per_m["Mergesort"]["cmps"]), 3)
        summary[reg]["t_tim_vs_quick"] = round(paired_t(per_m["Timsort"]["cmps"], per_m["Quicksort-3way"]["cmps"]), 3)
        summary[reg]["t_tim_vs_heap"] = round(paired_t(per_m["Timsort"]["cmps"], per_m["Heapsort"]["cmps"]), 3)

    r1, r2, r3 = summary["R1_Structured_Runs"], summary["R2_Uniform_Random"], summary["R3_Nearly_Sorted_95pct"]
    r1_ok = (r1["t_tim_vs_merge"] < -T_CRIT) and (r1["t_tim_vs_quick"] < -T_CRIT) and (r1["t_tim_vs_heap"] < -T_CRIT)
    r3_ok = (r3["t_tim_vs_merge"] < -T_CRIT) and (r3["t_tim_vs_quick"] < -T_CRIT)
    r2_close = abs(r2["Timsort"]["mean_cmps"] - r2["Mergesort"]["mean_cmps"]) / r2["Mergesort"]["mean_cmps"] < 0.05
    if r1_ok and r3_ok and r2_close:
        verdict = "有条件成立 (CONDITIONALLY SUPPORTED)"
    elif r1_ok or r3_ok:
        verdict = "部分成立 (PARTIALLY SUPPORTED)"
    else:
        verdict = "已否证 (REFUTED)"

    clean = {reg: {k: ({kk: vv for kk, vv in v.items() if kk != "raw"} if isinstance(v, dict) else v) for k, v in d.items()} for reg, d in summary.items()}
    out = {"project": "timsort-vs-mergesort-quicksort-heapsort-runs-lab--gem51w3--p11", "seeds": SEEDS, "df": 11, "t_crit_95": T_CRIT, "verdict": verdict, "floor_censored_count": 0, "checks": {"r1_ok": r1_ok, "r3_ok": r3_ok, "r2_close": r2_close}, "regimes": clean}
    base = os.path.dirname(os.path.abspath(__file__))
    json.dump(out, open(os.path.join(base, "results.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    m_names = list(methods.keys())
    for ax, reg in zip(axes, regimes):
        vals = [clean[reg][m]["mean_cmps"] / 1000.0 for m in m_names]
        errs = [clean[reg][m]["std_cmps"] / 1000.0 for m in m_names]
        bars = ax.bar(range(4), vals, yerr=errs, capsize=4, color=colors, alpha=0.9)
        ax.set_xticks(range(4)); ax.set_xticklabels(["Timsort", "Mergesort", "Quick-3w", "Heapsort"], fontsize=8.5)
        ax.set_title(reg.replace("_", " "), fontsize=10, fontweight="bold"); ax.set_ylabel("Comparisons (k)"); ax.grid(axis="y", alpha=0.3)
        ymax = max(vals[i] + errs[i] for i in range(4)); ax.set_ylim(0, ymax * 1.25)
        for b, v in zip(bars, vals): ax.text(b.get_x()+b.get_width()/2, b.get_height()+ymax*0.03, f"{v:.1f}k", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Batch 51 P11: Timsort vs Mergesort, Quicksort & Heapsort — {verdict.split('(')[-1].rstrip(')')}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92]); plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140); plt.close(fig)
    print("P11:", verdict, out["checks"])
    for reg in regimes: print(" ", reg, {m: clean[reg][m]["mean_cmps"] for m in m_names})

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--self-test", action="store_true"); ap.parse_args(); run_all()
