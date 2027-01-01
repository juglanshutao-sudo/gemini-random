#!/usr/bin/env python3
"""Exploratory R&D P11: Patience Sort vs Natural-Run Timsort, Top-Down Mergesort & Randomized Quicksort (gem100x6-p11).

Falsifiable Hypothesis:
  On nearly-sorted arrays (5% local swaps), Patience Sort reduces element comparison counts by >=15%
  compared to Top-Down Mergesort and Randomized Quicksort, while on uniformly random and reverse-sorted
  arrays it performs worse than Natural-Run Timsort due to pile-heap merge overhead (falsifiable if
  Patience Sort beats Timsort on all three distributions or fails to beat Mergesort on nearly-sorted data).
"""

from __future__ import annotations

import heapq
import json
import math
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [1001 + i * 37 for i in range(12)]
N = 2000
T_CRIT_DF11 = 2.201


def patience_sort_count(arr: list[int]) -> tuple[list[int], int]:
    comps = 0
    piles: list[list[int]] = []
    tops: list[int] = []
    for x in arr:
        lo, hi = 0, len(tops)
        while lo < hi:
            mid = (lo + hi) // 2
            comps += 1
            if tops[mid] >= x:
                hi = mid
            else:
                lo = mid + 1
        if lo == len(piles):
            piles.append([x])
            tops.append(x)
        else:
            piles[lo].append(x)
            tops[lo] = x
    # K-way merge from pile tops (each pile is non-increasing top-to-bottom)
    heap: list[tuple[int, int]] = []
    for idx, p in enumerate(piles):
        heap.append((p.pop(), idx))
    # Build heap with explicit comparison counter
    class _CounterItem:
        __slots__ = ("val", "idx")
        def __init__(self, val: int, idx: int) -> None:
            self.val = val
            self.idx = idx
        def __lt__(self, other: "_CounterItem") -> bool:
            nonlocal comps
            comps += 1
            return self.val < other.val

    c_heap = [_CounterItem(v, i) for v, i in heap]
    heapq.heapify(c_heap)
    out: list[int] = []
    while c_heap:
        item = heapq.heappop(c_heap)
        out.append(item.val)
        if piles[item.idx]:
            heapq.heappush(c_heap, _CounterItem(piles[item.idx].pop(), item.idx))
    return out, comps


def mergesort_count(arr: list[int]) -> tuple[list[int], int]:
    comps = 0
    def _ms(a: list[int]) -> list[int]:
        nonlocal comps
        if len(a) <= 1:
            return a
        mid = len(a) // 2
        left = _ms(a[:mid])
        right = _ms(a[mid:])
        res: list[int] = []
        i = j = 0
        while i < len(left) and j < len(right):
            comps += 1
            if left[i] <= right[j]:
                res.append(left[i]); i += 1
            else:
                res.append(right[j]); j += 1
        res.extend(left[i:])
        res.extend(right[j:])
        return res
    return _ms(list(arr)), comps


def natural_timsort_count(arr: list[int]) -> tuple[list[int], int]:
    """Natural-run detection (ascending or strictly descending reversed) + balanced pairwise merge."""
    comps = 0
    n = len(arr)
    runs: list[list[int]] = []
    i = 0
    while i < n:
        start = i
        if i + 1 < n:
            comps += 1
            if arr[i] <= arr[i + 1]:
                i += 1
                while i + 1 < n:
                    comps += 1
                    if arr[i] <= arr[i + 1]:
                        i += 1
                    else:
                        break
                runs.append(arr[start:i + 1])
            else:
                i += 1
                while i + 1 < n:
                    comps += 1
                    if arr[i] > arr[i + 1]:
                        i += 1
                    else:
                        break
                runs.append(arr[start:i + 1][::-1])
        else:
            runs.append([arr[i]])
        i += 1

    while len(runs) > 1:
        nxt: list[list[int]] = []
        for k in range(0, len(runs), 2):
            if k + 1 == len(runs):
                nxt.append(runs[k])
            else:
                L, R = runs[k], runs[k + 1]
                res: list[int] = []
                a = b = 0
                while a < len(L) and b < len(R):
                    comps += 1
                    if L[a] <= R[b]:
                        res.append(L[a]); a += 1
                    else:
                        res.append(R[b]); b += 1
                res.extend(L[a:]); res.extend(R[b:])
                nxt.append(res)
        runs = nxt
    return (runs[0] if runs else []), comps


def quicksort_count(arr: list[int], rng: random.Random) -> tuple[list[int], int]:
    comps = 0
    a = list(arr)
    def _qs(lo: int, hi: int) -> None:
        nonlocal comps
        if hi - lo <= 1:
            return
        piv_idx = rng.randrange(lo, hi)
        a[lo], a[piv_idx] = a[piv_idx], a[lo]
        piv = a[lo]
        lt, i, gt = lo, lo + 1, hi - 1
        while i <= gt:
            comps += 1
            if a[i] < piv:
                a[lt], a[i] = a[i], a[lt]
                lt += 1; i += 1
            else:
                comps += 1
                if a[i] > piv:
                    a[i], a[gt] = a[gt], a[i]
                    gt -= 1
                else:
                    i += 1
        _qs(lo, lt)
        _qs(gt + 1, hi)
    _qs(0, len(a))
    return a, comps


def gen_dataset(kind: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    if kind == "nearly_sorted":
        a = list(range(N))
        for _ in range(int(N * 0.05)):
            i = rng.randrange(N - 1)
            j = min(N - 1, i + rng.randint(1, 8))
            a[i], a[j] = a[j], a[i]
        return a
    if kind == "random_uniform":
        a = list(range(N))
        rng.shuffle(a)
        return a
    if kind == "reverse_sorted":
        a = list(range(N - 1, -1, -1))
        for _ in range(int(N * 0.02)):
            i = rng.randrange(N)
            j = rng.randrange(N)
            a[i], a[j] = a[j], a[i]
        return a
    raise ValueError(kind)


def paired_t(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / len(diffs)
    var = sum((d - mean_d) ** 2 for d in diffs) / (len(diffs) - 1)
    if var == 0.0:
        return {"mean_diff": mean_d, "t_stat": 0.0, "deterministic": True, "significant": abs(mean_d) > 0}
    se = math.sqrt(var / len(diffs))
    t = mean_d / se
    return {"mean_diff": mean_d, "t_stat": t, "deterministic": False, "significant": abs(t) > T_CRIT_DF11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["nearly_sorted", "random_uniform", "reverse_sorted"]
    algos = ["PatienceSort", "NaturalTimsort", "Mergesort", "RandQuicksort"]
    raw: dict[str, dict[str, list[int]]] = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            data = gen_dataset(r, s)
            ref = sorted(data)
            o1, c1 = patience_sort_count(data)
            o2, c2 = natural_timsort_count(data)
            o3, c3 = mergesort_count(data)
            o4, c4 = quicksort_count(data, random.Random(s + 999))
            assert o1 == ref and o2 == ref and o3 == ref and o4 == ref, f"Sort mismatch in {r} seed {s}"
            raw[r]["PatienceSort"].append(c1)
            raw[r]["NaturalTimsort"].append(c2)
            raw[r]["Mergesort"].append(c3)
            raw[r]["RandQuicksort"].append(c4)

    summary = {}
    stats = {}
    for r in regimes:
        summary[r] = {a: {"mean": float(np.mean(raw[r][a])), "std": float(np.std(raw[r][a], ddof=1))} for a in algos}
        stats[r] = {
            "Patience_vs_Mergesort": paired_t(raw[r]["PatienceSort"], raw[r]["Mergesort"]),
            "Patience_vs_Timsort": paired_t(raw[r]["PatienceSort"], raw[r]["NaturalTimsort"]),
            "Patience_vs_Quicksort": paired_t(raw[r]["PatienceSort"], raw[r]["RandQuicksort"]),
        }

    # Check hypothesis honestly
    ns_ps = summary["nearly_sorted"]["PatienceSort"]["mean"]
    ns_ms = summary["nearly_sorted"]["Mergesort"]["mean"]
    ns_qs = summary["nearly_sorted"]["RandQuicksort"]["mean"]
    ns_ts = summary["nearly_sorted"]["NaturalTimsort"]["mean"]
    ru_ps = summary["random_uniform"]["PatienceSort"]["mean"]
    ru_ts = summary["random_uniform"]["NaturalTimsort"]["mean"]
    rv_ps = summary["reverse_sorted"]["PatienceSort"]["mean"]
    rv_ts = summary["reverse_sorted"]["NaturalTimsort"]["mean"]

    red_ms = (ns_ms - ns_ps) / ns_ms * 100.0
    red_qs = (ns_qs - ns_ps) / ns_qs * 100.0
    cond1 = (red_ms >= 15.0 and red_qs >= 15.0 and stats["nearly_sorted"]["Patience_vs_Mergesort"]["significant"])
    cond2 = (ru_ps > ru_ts and rv_ps > rv_ts)
    if cond1 and cond2:
        verdict = "有条件成立"
    elif cond1 or cond2:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "patiencesort-vs-timsort-mergesort-quicksort-lab--gem100x6--p11",
        "n": N,
        "seeds": len(SEEDS),
        "t_crit_df11": T_CRIT_DF11,
        "summary": summary,
        "paired_t": stats,
        "nearly_sorted_reduction_vs_mergesort_pct": round(red_ms, 2),
        "nearly_sorted_reduction_vs_quicksort_pct": round(red_qs, 2),
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=130)
    x = np.arange(len(regimes))
    width = 0.19
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    labels = ["Nearly Sorted (5% swaps)", "Uniform Random", "Reverse Sorted (2% noise)"]
    for i, a in enumerate(algos):
        means = [summary[r][a]["mean"] for r in regimes]
        stds = [summary[r][a]["std"] for r in regimes]
        bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=3, label=a, color=colors[i], alpha=0.9)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + sd + 600, f"{m/1000:.1f}k", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Element Comparisons (mean ± SD, 12 seeds)")
    ax.set_title(f"Patience Sort vs Timsort / Mergesort / Quicksort (N={N}) — Verdict: {verdict_en}", pad=12)
    ax.set_ylim(0, max(summary[r][a]["mean"] for r in regimes for a in algos) * 1.30)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper center", ncol=4, frameon=True)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P11 PASS | verdict={verdict} | nearly_sorted red_vs_ms={red_ms:.2f}% red_vs_qs={red_qs:.2f}% | ns_ps={ns_ps:.1f} ns_ts={ns_ts:.1f} rv_ps={rv_ps:.1f} rv_ts={rv_ts:.1f}")


if __name__ == "__main__":
    main()
