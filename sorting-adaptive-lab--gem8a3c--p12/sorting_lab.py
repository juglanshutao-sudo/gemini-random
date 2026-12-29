#!/usr/bin/env python3
"""Adaptive Sorting under Presortedness & Duplicates Lab (Batch 5 P12 - Exploratory R&D)
Refutable Hypotheses:
  H1 (Presortedness): Natural Merge Sort (detecting ascending/descending runs) performs >= 3x
     fewer key comparisons than Median-of-3 Quicksort and Heapsort on 95%-sorted arrays
     (N=4,000, 10 seeds).
  H2 (Duplicates): 3-Way Dutch National Flag Quicksort performs >= 2x fewer comparisons than
     2-Way Hoare/Lomuto Quicksort on high-duplicate (10-distinct-key) arrays while staying
     within <= 1.15x comparisons on uniform random permutations.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def natural_merge_sort(arr: List[int]) -> Tuple[List[int], int]:
    a = list(arr)
    n = len(a)
    comps = 0
    if n <= 1:
        return a, 0
    # Detect natural ascending & strictly descending runs
    runs: List[Tuple[int, int]] = []
    i = 0
    while i < n:
        start = i
        if i + 1 < n:
            comps += 1
            if a[i + 1] < a[i]:
                i += 1
                while i + 1 < n:
                    comps += 1
                    if a[i + 1] < a[i]:
                        i += 1
                    else:
                        break
                a[start:i + 1] = reversed(a[start:i + 1])
            else:
                i += 1
                while i + 1 < n:
                    comps += 1
                    if a[i + 1] >= a[i]:
                        i += 1
                    else:
                        break
        runs.append((start, i + 1))
        i += 1

    while len(runs) > 1:
        new_runs: List[Tuple[int, int]] = []
        for j in range(0, len(runs), 2):
            if j + 1 >= len(runs):
                new_runs.append(runs[j])
                continue
            l1, r1 = runs[j]
            l2, r2 = runs[j + 1]
            left, right = a[l1:r1], a[l2:r2]
            merged: List[int] = []
            p = q = 0
            while p < len(left) and q < len(right):
                comps += 1
                if left[p] <= right[q]:
                    merged.append(left[p]); p += 1
                else:
                    merged.append(right[q]); q += 1
            if p < len(left):
                merged.extend(left[p:])
            if q < len(right):
                merged.extend(right[q:])
            a[l1:r2] = merged
            new_runs.append((l1, r2))
        runs = new_runs
    return a, comps


def quicksort_2way(arr: List[int]) -> Tuple[List[int], int]:
    a = list(arr)
    comps = 0
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        mid = (lo + hi) // 2
        # Median-of-3 pivot
        comps += 3
        if a[mid] < a[lo]:
            a[lo], a[mid] = a[mid], a[lo]
        if a[hi] < a[lo]:
            a[lo], a[hi] = a[hi], a[lo]
        if a[hi] < a[mid]:
            a[mid], a[hi] = a[hi], a[mid]
        pivot = a[mid]
        i, j = lo - 1, hi + 1
        while True:
            i += 1
            while True:
                comps += 1
                if a[i] < pivot:
                    i += 1
                else:
                    break
            j -= 1
            while True:
                comps += 1
                if a[j] > pivot:
                    j -= 1
                else:
                    break
            if i >= j:
                break
            a[i], a[j] = a[j], a[i]
        stack.append((lo, j))
        stack.append((j + 1, hi))
    return a, comps


def quicksort_3way(arr: List[int]) -> Tuple[List[int], int]:
    a = list(arr)
    comps = 0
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
            comps += 1
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            else:
                comps += 1
                if a[i] > pivot:
                    a[i], a[gt] = a[gt], a[i]
                    gt -= 1
                else:
                    i += 1
        stack.append((lo, lt - 1))
        stack.append((gt + 1, hi))
    return a, comps


def heapsort(arr: List[int]) -> Tuple[List[int], int]:
    a = list(arr)
    n = len(a)
    comps = 0

    def sift_down(start: int, end: int) -> None:
        nonlocal comps
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end:
                comps += 1
                if a[child] < a[child + 1]:
                    child += 1
            comps += 1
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
    return a, comps


def make_workloads(n: int, seed: int) -> Dict[str, List[int]]:
    rng = random.Random(seed)
    uniform = list(range(n))
    rng.shuffle(uniform)

    nearly = list(range(n))
    for _ in range(int(0.05 * n)):
        i, j = rng.randrange(n), rng.randrange(n)
        nearly[i], nearly[j] = nearly[j], nearly[i]

    dups10 = [rng.randrange(10) for _ in range(n)]
    rev_chunks = []
    for k in range(0, n, 250):
        rev_chunks.extend(range(min(n, k + 250) - 1, k - 1, -1))
    return {"uniform": uniform, "nearly_sorted_95": nearly, "duplicates_10": dups10, "reverse_runs": rev_chunks}


def run_benchmark(n: int = 4000, seeds: int = 10) -> Dict:
    algos = {
        "NaturalMerge": natural_merge_sort,
        "Quick2Way": quicksort_2way,
        "Quick3Way": quicksort_3way,
        "Heapsort": heapsort,
    }
    workloads = ["uniform", "nearly_sorted_95", "duplicates_10", "reverse_runs"]
    data: Dict[str, Dict[str, List[int]]] = {w: {a: [] for a in algos} for w in workloads}

    for seed in range(seeds):
        ws = make_workloads(n, 500 + seed)
        for wname, arr in ws.items():
            ref = sorted(arr)
            for aname, fn in algos.items():
                out, c = fn(arr)
                assert out == ref, f"{aname} failed on {wname}"
                data[wname][aname].append(c)

    summary = {"n": n, "seeds": seeds, "comparisons": {}}
    for w in workloads:
        summary["comparisons"][w] = {
            a: {"mean": round(float(np.mean(data[w][a])), 1), "std": round(float(np.std(data[w][a])), 1)}
            for a in algos
        }

    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(8.6, 4.8), dpi=130)
    x = np.arange(len(workloads))
    width = 0.2
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    for idx, (aname, col) in enumerate(zip(algos.keys(), colors)):
        means = [summary["comparisons"][w][aname]["mean"] / 1000.0 for w in workloads]
        ax.bar(x + (idx - 1.5) * width, means, width, label=aname, color=col)
    ax.set_xticks(x)
    ax.set_xticklabels(["Uniform", "95% Sorted", "10-Key Dups", "Reverse Runs"])
    ax.set_ylabel("Key Comparisons (thousands)")
    ax.set_title(f"Adaptive Sorting Comparison Count (N={n:,}, {seeds} Seeds)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "sorting_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_benchmark(4000, 10), indent=2))
