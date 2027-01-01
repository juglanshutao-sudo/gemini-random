#!/usr/bin/env python3
"""Exploratory R&D P15: Boyer-Moore Majority Voting vs Hash Counting, Sorting-Median & Random-Sampling (gem100x6-p15).

Falsifiable Hypothesis:
  On streaming arrays of length N=50,000 across strong-majority (70%), narrow-majority (51%), and
  no-majority (45% top) adversarial streams (12 seeds):
  1) Two-pass Boyer-Moore Voting achieves 100% exact accuracy while using O(1) auxiliary memory
     (<=2 scalar slots vs O(U) hash-table entries and O(N) sort copies), and
  2) Fixed-budget Random Sampling (k=64 samples without full verification) fails >30% of the time on
     narrow-51% and no-majority-45% streams, whereas single-pass Boyer-Moore without the verification
     pass produces 100% false positives on no-majority streams.
"""

from __future__ import annotations

import json
import math
import random
import time
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [4013 + i * 47 for i in range(12)]
N = 50000
SAMPLE_K = 64
T_CRIT_DF11 = 2.201


def gen_stream(kind: str, seed: int) -> tuple[list[int], int | None]:
    rng = random.Random(seed)
    if kind == "strong_70":
        maj_n = int(N * 0.70)
        arr = [777] * maj_n + [rng.randrange(1, 500) for _ in range(N - maj_n)]
        rng.shuffle(arr)
        return arr, 777
    if kind == "narrow_51":
        maj_n = int(N * 0.51)
        arr = [777] * maj_n + [rng.randrange(1, 500) for _ in range(N - maj_n)]
        rng.shuffle(arr)
        return arr, 777
    if kind == "no_majority_45":
        top_n = int(N * 0.45)
        arr = [777] * top_n + [rng.randrange(1, 500) for _ in range(N - top_n)]
        rng.shuffle(arr)
        return arr, None
    raise ValueError(kind)


def boyer_moore_exact(arr: list[int]) -> tuple[int | None, int, float]:
    t0 = time.perf_counter()
    cand = None
    cnt = 0
    for x in arr:
        if cnt == 0:
            cand = x
            cnt = 1
        elif x == cand:
            cnt += 1
        else:
            cnt -= 1
    # Pass 2 verification
    verify = sum(1 for x in arr if x == cand)
    dt = (time.perf_counter() - t0) * 1000.0
    return (cand if verify > len(arr) // 2 else None), 2, dt


def boyer_moore_unverified(arr: list[int]) -> tuple[int | None, int, float]:
    t0 = time.perf_counter()
    cand = None
    cnt = 0
    for x in arr:
        if cnt == 0:
            cand = x
            cnt = 1
        elif x == cand:
            cnt += 1
        else:
            cnt -= 1
    dt = (time.perf_counter() - t0) * 1000.0
    return cand, 2, dt


def hash_count_exact(arr: list[int]) -> tuple[int | None, int, float]:
    t0 = time.perf_counter()
    c = Counter(arr)
    top_val, top_cnt = c.most_common(1)[0]
    dt = (time.perf_counter() - t0) * 1000.0
    return (top_val if top_cnt > len(arr) // 2 else None), len(c), dt


def sort_median_exact(arr: list[int]) -> tuple[int | None, int, float]:
    t0 = time.perf_counter()
    s = sorted(arr)
    cand = s[len(s) // 2]
    verify = sum(1 for x in s if x == cand)
    dt = (time.perf_counter() - t0) * 1000.0
    return (cand if verify > len(s) // 2 else None), len(s), dt


def random_sample_approx(arr: list[int], rng: random.Random) -> tuple[int | None, int, float]:
    t0 = time.perf_counter()
    picks = [arr[rng.randrange(len(arr))] for _ in range(SAMPLE_K)]
    c = Counter(picks)
    top_val, top_cnt = c.most_common(1)[0]
    dt = (time.perf_counter() - t0) * 1000.0
    return (top_val if top_cnt > SAMPLE_K // 2 else None), len(c), dt


def paired_t(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / len(diffs)
    var = sum((d - mean_d) ** 2 for d in diffs) / (len(diffs) - 1)
    if var == 0.0:
        return {"mean_diff": mean_d, "t_stat": 0.0, "deterministic": True, "significant": abs(mean_d) > 0}
    t = mean_d / math.sqrt(var / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t, "deterministic": False, "significant": abs(t) > T_CRIT_DF11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["strong_70", "narrow_51", "no_majority_45"]
    algos = ["BoyerMoore_2Pass", "BoyerMoore_1Pass", "HashCount", "SortMedian", "RandSample_k64"]
    acc_raw = {r: {a: [] for a in algos} for r in regimes}
    mem_raw = {r: {a: [] for a in algos} for r in regimes}
    ms_raw = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            arr, truth = gen_stream(r, s)
            # Ground-truth exact check
            c_ref = Counter(arr)
            tv, tc = c_ref.most_common(1)[0]
            exact_truth = tv if tc > N // 2 else None
            assert exact_truth == truth, f"Stream generator truth mismatch in {r}"

            res_bm2 = boyer_moore_exact(arr)
            res_bm1 = boyer_moore_unverified(arr)
            res_hc = hash_count_exact(arr)
            res_sm = sort_median_exact(arr)
            res_rs = random_sample_approx(arr, random.Random(s + 555))

            assert res_bm2[0] == exact_truth and res_hc[0] == exact_truth and res_sm[0] == exact_truth
            for name, (pred, mem, dt) in (
                ("BoyerMoore_2Pass", res_bm2),
                ("BoyerMoore_1Pass", res_bm1),
                ("HashCount", res_hc),
                ("SortMedian", res_sm),
                ("RandSample_k64", res_rs),
            ):
                acc_raw[r][name].append(100.0 if pred == exact_truth else 0.0)
                mem_raw[r][name].append(mem)
                ms_raw[r][name].append(dt)

    summary = {
        r: {
            a: {
                "accuracy_pct": float(np.mean(acc_raw[r][a])),
                "aux_slots_mean": float(np.mean(mem_raw[r][a])),
                "time_ms_mean": float(np.mean(ms_raw[r][a])),
            } for a in algos
        } for r in regimes
    }
    stats = {
        "mem_BM2_vs_HashCount_narrow51": paired_t(mem_raw["narrow_51"]["BoyerMoore_2Pass"], mem_raw["narrow_51"]["HashCount"]),
        "acc_BM2_vs_RandSample_narrow51": paired_t(acc_raw["narrow_51"]["BoyerMoore_2Pass"], acc_raw["narrow_51"]["RandSample_k64"]),
        "acc_BM2_vs_BM1_noMaj": paired_t(acc_raw["no_majority_45"]["BoyerMoore_2Pass"], acc_raw["no_majority_45"]["BoyerMoore_1Pass"]),
    }

    bm2_exact = all(summary[r]["BoyerMoore_2Pass"]["accuracy_pct"] == 100.0 for r in regimes)
    bm1_nomaj_fail = summary["no_majority_45"]["BoyerMoore_1Pass"]["accuracy_pct"] == 0.0
    rs_narrow_fail = 100.0 - summary["narrow_51"]["RandSample_k64"]["accuracy_pct"]
    rs_nomaj_fail = 100.0 - summary["no_majority_45"]["RandSample_k64"]["accuracy_pct"]
    rs_fails_30 = (rs_narrow_fail > 30.0) and (rs_nomaj_fail > 30.0)

    if bm2_exact and bm1_nomaj_fail and rs_fails_30:
        verdict = "成立"
    elif bm2_exact and bm1_nomaj_fail and (rs_narrow_fail > 15.0 or rs_nomaj_fail > 15.0):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "boyer-moore-majority-vs-sort-hash-select-lab--gem100x6--p15",
        "n": N,
        "sample_k": SAMPLE_K,
        "seeds": len(SEEDS),
        "t_crit_df11": T_CRIT_DF11,
        "summary": summary,
        "paired_t": stats,
        "rand_sample_narrow51_error_pct": round(rs_narrow_fail, 2),
        "rand_sample_nomaj45_error_pct": round(rs_nomaj_fail, 2),
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.7), dpi=130)
    colors = ["#2563eb", "#9333ea", "#10b981", "#f59e0b", "#ef4444"]
    x = np.arange(len(regimes))
    width = 0.16
    rlabels = ["Strong (70%)", "Narrow (51%)", "No Majority (45%)"]
    for i, a in enumerate(algos):
        accs = [summary[r][a]["accuracy_pct"] for r in regimes]
        ax1.bar(x + (i - 2) * width, accs, width, label=a, color=colors[i], alpha=0.9)
    ax1.set_xticks(x); ax1.set_xticklabels(rlabels, fontsize=9)
    ax1.set_ylabel("Exact Majority Detection Accuracy (%)")
    ax1.set_ylim(0, 134)
    ax1.set_title("Accuracy Across Stream Regimes")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="upper center", fontsize=7.5, ncol=2)

    m_algos = ["BoyerMoore_2Pass", "HashCount", "SortMedian", "RandSample_k64"]
    m_short = ["BM-2Pass", "HashCount", "SortMedian", "Sample(64)"]
    m_vals = [summary["narrow_51"][a]["aux_slots_mean"] for a in m_algos]
    m_cols = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    bars2 = ax2.bar(np.arange(len(m_algos)), m_vals, color=m_cols, alpha=0.9)
    ax2.set_yscale("log")
    for b, m in zip(bars2, m_vals):
        ax2.text(b.get_x() + b.get_width() / 2, m * 1.25, f"{m:.0f}", ha="center", va="bottom", fontsize=9)
    ax2.set_xticks(np.arange(len(m_algos))); ax2.set_xticklabels(m_short, fontsize=9)
    ax2.set_ylabel("Auxiliary Memory Slots (log scale)")
    ax2.set_ylim(1, max(m_vals) * 4)
    ax2.set_title("Auxiliary Space Footprint (Narrow 51%)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle(f"Boyer-Moore Majority Voting vs Hash / Sort / Sampling (N={N}) — Verdict: {verdict_en}", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P15 PASS | verdict={verdict} | rs_narrow_err={rs_narrow_fail:.1f}% rs_nomaj_err={rs_nomaj_fail:.1f}% | bm2_slots={summary['narrow_51']['BoyerMoore_2Pass']['aux_slots_mean']:.0f} hc_slots={summary['narrow_51']['HashCount']['aux_slots_mean']:.0f}")


if __name__ == "__main__":
    main()
