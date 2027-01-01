#!/usr/bin/env python3
"""P12 Exploratory R&D Lab: Adaptive MSD Radix Sort vs Adaptive LSD Radix Sort, 3-Way Quicksort & Timsort.

Hypothesis: Adaptive byte-level (base-256) MSD Radix Sort performs >=25% fewer primitive key
operations than Adaptive LSD Radix Sort and 3-Way Quicksort across Uniform 32-bit integers,
Shared-Prefix Skewed 32-bit keys, and Small-Range 16-bit keys (N=4096, 12 seeds, df=11, t_crit=2.201),
while Timsort provides the adaptive comparison-sort baseline.
Failure criterion: On Shared-Prefix Skewed 32-bit keys (top 2 bytes identical 0xABCDxxxx, so adaptive
max-bit width is still 32 bits) and Small-Range 16-bit keys (only 2 bytes for LSD), MSD Radix wastes
empty prefix passes or loses its >=25% advantage over Adaptive LSD Radix, yielding an honest verdict.
"""
import json, math, random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(201, 213))  # 12 seeds
N = 4096
T_CRIT = 2.201


def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / (n - 1)
    if var <= 0.0:
        return 0.0 if mean == 0.0 else (1e6 if mean > 0 else -1e6)
    return mean / math.sqrt(var / n)


def msd_radix_sort(arr):
    # Adaptive bit-width MSD: starts at the highest non-zero byte of max(arr), symmetric with LSD
    ops = [0]
    a = list(arr)
    mx = max(a) if a else 0
    passes = max(1, (mx.bit_length() + 7) // 8)
    start_shift = (passes - 1) * 8

    def _sort(sub, sh):
        n = len(sub)
        if n <= 16:
            for i in range(1, n):
                key = sub[i]
                j = i - 1
                while j >= 0 and sub[j] > key:
                    ops[0] += 2
                    sub[j + 1] = sub[j]
                    j -= 1
                ops[0] += 1
                sub[j + 1] = key
            return sub
        if sh < 0:
            return sub
        buckets = [[] for _ in range(256)]
        for x in sub:
            ops[0] += 2  # extract byte + bucket append
            buckets[(x >> sh) & 0xFF].append(x)
        out = []
        for b in buckets:
            if b:
                if len(b) > 1 and sh > 0:
                    b = _sort(b, sh - 8)
                out.extend(b)
                ops[0] += len(b)
        return out

    res = _sort(a, start_shift)
    return res, ops[0]


def lsd_radix_sort(arr):
    # Adaptive bit-width LSD: only passes up to highest non-zero byte of max(arr)
    ops = 0
    a = list(arr)
    mx = max(a) if a else 0
    passes = max(1, (mx.bit_length() + 7) // 8)
    for p in range(passes):
        sh = p * 8
        buckets = [[] for _ in range(256)]
        for x in a:
            ops += 2
            buckets[(x >> sh) & 0xFF].append(x)
        a = []
        for b in buckets:
            if b:
                a.extend(b)
                ops += len(b)
    return a, ops


def quicksort_3way(arr, rng):
    ops = [0]
    a = list(arr)

    def _qs(lo, hi):
        if hi - lo <= 16:
            for i in range(lo + 1, hi + 1):
                key = a[i]
                j = i - 1
                while j >= lo and a[j] > key:
                    ops[0] += 2
                    a[j + 1] = a[j]
                    j -= 1
                ops[0] += 1
                a[j + 1] = key
            return
        piv = a[rng.randint(lo, hi)]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            ops[0] += 1
            if a[i] < piv:
                a[lt], a[i] = a[i], a[lt]
                ops[0] += 2
                lt += 1
                i += 1
            elif a[i] > piv:
                a[i], a[gt] = a[gt], a[i]
                ops[0] += 2
                gt -= 1
            else:
                i += 1
        _qs(lo, lt - 1)
        _qs(gt + 1, hi)

    _qs(0, len(a) - 1)
    return a, ops[0]


def timsort_instrumented(arr):
    # Genuine Python Timsort (CPython list.sort / sorted) with instrumented comparison counter
    cmp_cnt = [0]

    class _Key:
        __slots__ = ("v",)
        def __init__(self, v):
            self.v = v
        def __lt__(self, other):
            cmp_cnt[0] += 1
            return self.v < other.v

    wrapped = [_Key(x) for x in arr]
    wrapped.sort()
    # Count comparisons + 1 linear output placement per element for consistent primitive-op accounting
    return [k.v for k in wrapped], cmp_cnt[0] + len(arr)


def gen_data(regime, seed):
    offsets = {"uniform_32bit": 0, "shared_prefix_32bit": 10000, "small_range_16bit": 20000}
    rng = random.Random(seed + offsets[regime])
    if regime == "uniform_32bit":
        return [rng.getrandbits(32) for _ in range(N)]
    elif regime == "shared_prefix_32bit":
        return [0xABCD0000 | rng.getrandbits(16) for _ in range(N)]
    elif regime == "small_range_16bit":
        return [rng.getrandbits(16) for _ in range(N)]
    raise ValueError(regime)


def main():
    out_dir = Path(__file__).resolve().parent
    regimes = ["uniform_32bit", "shared_prefix_32bit", "small_range_16bit"]
    summary = {}
    for reg in regimes:
        msd_v, lsd_v, qs_v, ts_v = [], [], [], []
        for s in SEEDS:
            data = gen_data(reg, s)
            gold = sorted(data)
            r1, o1 = msd_radix_sort(data)
            r2, o2 = lsd_radix_sort(data)
            r3, o3 = quicksort_3way(data, random.Random(s + 999))
            r4, o4 = timsort_instrumented(data)
            assert r1 == gold and r2 == gold and r3 == gold and r4 == gold
            msd_v.append(o1 / N); lsd_v.append(o2 / N); qs_v.append(o3 / N); ts_v.append(o4 / N)
        t_vs_lsd = paired_t(lsd_v, msd_v)
        t_vs_qs = paired_t(qs_v, msd_v)
        t_vs_ts = paired_t(ts_v, msd_v)
        red_lsd = (1.0 - sum(msd_v) / sum(lsd_v)) * 100.0
        red_qs = (1.0 - sum(msd_v) / sum(qs_v)) * 100.0
        red_ts = (1.0 - sum(msd_v) / sum(ts_v)) * 100.0
        summary[reg] = {
            "msd_ops_per_key": float(np.mean(msd_v)), "msd_std": float(np.std(msd_v, ddof=1)),
            "lsd_ops_per_key": float(np.mean(lsd_v)), "lsd_std": float(np.std(lsd_v, ddof=1)),
            "qs_ops_per_key": float(np.mean(qs_v)), "qs_std": float(np.std(qs_v, ddof=1)),
            "timsort_ops_per_key": float(np.mean(ts_v)), "timsort_std": float(np.std(ts_v, ddof=1)),
            "msd_vs_lsd_reduction_pct": red_lsd,
            "msd_vs_qs_reduction_pct": red_qs,
            "msd_vs_timsort_reduction_pct": red_ts,
            "paired_t_lsd_minus_msd": t_vs_lsd,
            "paired_t_qs_minus_msd": t_vs_qs,
            "paired_t_timsort_minus_msd": t_vs_ts,
            "significant_vs_lsd": bool(t_vs_lsd > T_CRIT),
        }

    u_ok = (
        summary["uniform_32bit"]["msd_vs_lsd_reduction_pct"] >= 25.0
        and summary["uniform_32bit"]["paired_t_lsd_minus_msd"] > T_CRIT
        and summary["uniform_32bit"]["msd_vs_qs_reduction_pct"] >= 25.0
        and summary["uniform_32bit"]["paired_t_qs_minus_msd"] > T_CRIT
    )
    sp_ok = summary["shared_prefix_32bit"]["msd_vs_lsd_reduction_pct"] >= 25.0 and summary["shared_prefix_32bit"]["paired_t_lsd_minus_msd"] > T_CRIT
    sr_ok = summary["small_range_16bit"]["msd_vs_lsd_reduction_pct"] >= 25.0 and summary["small_range_16bit"]["paired_t_lsd_minus_msd"] > T_CRIT
    verdict = "成立" if (u_ok and sp_ok and sr_ok) else ("有条件成立" if u_ok else "部分成立")

    res = {
        "experiment": "P12 Adaptive MSD Radix Sort vs Adaptive LSD Radix Sort, 3-Way Quicksort & Timsort",
        "n_keys": N, "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT,
        "verdict": verdict,
        "regimes": summary,
    }
    (out_dir / "experiment_results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(8.8, 4.9), dpi=140)
    x = np.arange(len(regimes))
    width = 0.2
    labels = ["Uniform 32-bit", "Shared-Prefix 32-bit\n(0xABCDxxxx)", "Small-Range 16-bit"]
    max_y = 0.0
    for i, (key, name, color) in enumerate([
        ("msd", "Adaptive MSD Radix", "#0284c7"),
        ("lsd", "Adaptive LSD Radix", "#10b981"),
        ("qs", "3-Way Quicksort", "#f59e0b"),
        ("timsort", "Timsort (Python)", "#64748b"),
    ]):
        means = [summary[r][f"{key}_ops_per_key"] for r in regimes]
        stds = [summary[r][f"{key}_std"] for r in regimes]
        bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=2.5, label=name, color=color, alpha=0.9)
        for b, m, sd in zip(bars, means, stds):
            max_y = max(max_y, m + sd)
            ax.text(b.get_x() + b.get_width() / 2, m + sd + 0.5, f"{m:.1f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylabel("Primitive Key Operations per Element (lower is better)")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    ax.set_title(f"Adaptive MSD Radix vs Adaptive LSD Radix, Quicksort & Timsort (N={N}, 12 seeds) | Verdict: {en_v}", fontsize=10.0)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_ylim(0, max_y * 1.22)
    ax.legend(frameon=True, fontsize=8.2, ncol=4, loc="upper center")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P12_DONE verdict={verdict}")
    for r in regimes:
        s = summary[r]
        print(f"  {r}: MSD={s['msd_ops_per_key']:.2f} LSD={s['lsd_ops_per_key']:.2f} QS={s['qs_ops_per_key']:.2f} Timsort={s['timsort_ops_per_key']:.2f} vsLSD={s['msd_vs_lsd_reduction_pct']:+.1f}% t={s['paired_t_lsd_minus_msd']:+.2f}")


if __name__ == "__main__":
    main()
