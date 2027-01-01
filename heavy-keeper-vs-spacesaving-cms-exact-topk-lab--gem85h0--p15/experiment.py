#!/usr/bin/env python3
"""Exploratory R&D (P15): HeavyKeeper (Yang et al. 2018) vs Space-Saving, CMS-MinHeap & Exact Top-K."""
import bisect
import json
import math
import random
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(12))
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
PRIME = (1 << 61) - 1


def paired_ttest(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    sd = math.sqrt(sum((d - mean_d) ** 2 for d in diffs) / (n - 1)) if n > 1 else 0.0
    if sd < 1e-12:
        return {"mean_diff": mean_d, "sd": 0.0, "t": None, "sig": abs(mean_d) > 1e-12, "note": "deterministic"}
    t_val = mean_d / (sd / math.sqrt(n))
    return {"mean_diff": mean_d, "sd": sd, "t": t_val, "sig": abs(t_val) > T_CRIT_11, "note": "paired_t_df11"}


def gen_zipf_stream(n_items, universe, alpha, rng):
    weights = [1.0 / ((i + 1) ** alpha) for i in range(universe)]
    tot = sum(weights)
    cdf, acc = [], 0.0
    for w in weights:
        acc += w / tot
        cdf.append(acc)
    return [bisect.bisect_left(cdf, rng.random()) for _ in range(n_items)]


def run_heavykeeper(stream, d, w, k, rng, b=1.08):
    h_ab = [(rng.randrange(1, PRIME), rng.randrange(PRIME)) for _ in range(d)]
    tbl_k = [[-1] * w for _ in range(d)]
    tbl_c = [[0] * w for _ in range(d)]
    for x in stream:
        for r in range(d):
            idx = ((h_ab[r][0] * x + h_ab[r][1]) % PRIME) % w
            cur_k = tbl_k[r][idx]
            cur_c = tbl_c[r][idx]
            if cur_c == 0:
                tbl_k[r][idx] = x
                tbl_c[r][idx] = 1
            elif cur_k == x:
                tbl_c[r][idx] = cur_c + 1
            else:
                if rng.random() < (b ** (-cur_c)):
                    cur_c -= 1
                    if cur_c <= 0:
                        tbl_k[r][idx] = x
                        tbl_c[r][idx] = 1
                    else:
                        tbl_c[r][idx] = cur_c
    est = {}
    for r in range(d):
        for idx in range(w):
            if tbl_c[r][idx] > 0:
                it = tbl_k[r][idx]
                if tbl_c[r][idx] > est.get(it, 0):
                    est[it] = tbl_c[r][idx]
    topk = sorted(est.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
    return dict(topk)


def run_spacesaving(stream, m, k):
    counts = {}
    for x in stream:
        if x in counts:
            counts[x] += 1
        elif len(counts) < m:
            counts[x] = 1
        else:
            min_item = min(counts, key=counts.get)
            min_val = counts.pop(min_item)
            counts[x] = min_val + 1
    topk = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
    return dict(topk)


def run_cms_heap(stream, d, w, k, rng):
    h_ab = [(rng.randrange(1, PRIME), rng.randrange(PRIME)) for _ in range(d)]
    tbl = [[0] * w for _ in range(d)]
    heap = {}
    for x in stream:
        est = None
        for r in range(d):
            idx = ((h_ab[r][0] * x + h_ab[r][1]) % PRIME) % w
            tbl[r][idx] += 1
            v = tbl[r][idx]
            if est is None or v < est:
                est = v
        if x in heap:
            heap[x] = est
        elif len(heap) < k:
            heap[x] = est
        else:
            min_item = min(heap, key=heap.get)
            if est > heap[min_item]:
                del heap[min_item]
                heap[x] = est
    return heap


def eval_topk(pred_dict, exact_freq, true_topk_set):
    pred_set = set(pred_dict.keys())
    matched = pred_set & true_topk_set
    tp = len(matched)
    denom = len(pred_set) + len(true_topk_set)
    f1 = (2.0 * tp / denom) if denom > 0 else 0.0
    full_are = sum(abs(pred_dict.get(it, 0) - exact_freq[it]) / exact_freq[it] for it in true_topk_set) / len(true_topk_set)
    matched_are = (
        sum(abs(pred_dict[it] - exact_freq[it]) / exact_freq[it] for it in matched) / len(matched)
        if matched else 1.0
    )
    return f1, full_are, matched_are


def main():
    n_items, universe, alpha, K = 15000, 3000, 1.2, 20
    # Sketch table budget = 64 buckets (HK: 2x32, Space-Saving: 64 entries, CMS-MinHeap: 2x32 counters + K=20 auxiliary heap)
    methods_all = ("HeavyKeeper", "Space-Saving", "CMS-MinHeap", "Exact-TopK")
    f1s = {m: [] for m in methods_all}
    ares = {m: [] for m in methods_all}
    matched_ares = {m: [] for m in methods_all}
    for seed in SEEDS:
        stream = gen_zipf_stream(n_items, universe, alpha, random.Random(9000 + seed))
        exact_freq = {}
        for x in stream:
            exact_freq[x] = exact_freq.get(x, 0) + 1
        true_topk = sorted(exact_freq.items(), key=lambda kv: (-kv[1], kv[0]))[:K]
        true_set = {it for it, _ in true_topk}

        hk = run_heavykeeper(stream, 2, 32, K, random.Random(9100 + seed))
        ss = run_spacesaving(stream, 64, K)
        cm = run_cms_heap(stream, 2, 32, K, random.Random(9200 + seed))
        ex = dict(true_topk)

        for name, dmap in [("HeavyKeeper", hk), ("Space-Saving", ss), ("CMS-MinHeap", cm), ("Exact-TopK", ex)]:
            f1, full_are, m_are = eval_topk(dmap, exact_freq, true_set)
            f1s[name].append(f1)
            ares[name].append(full_are)
            matched_ares[name].append(m_are)

    res = {
        "project": "P15",
        "seeds": len(SEEDS),
        "budget_buckets": 64,
        "cms_aux_heap_entries": K,
        "K": K,
        "f1_mean": {m: statistics.mean(v) for m, v in f1s.items()},
        "f1_sd": {m: statistics.stdev(v) for m, v in f1s.items()},
        "are_mean": {m: statistics.mean(v) for m, v in ares.items()},
        "are_sd": {m: statistics.stdev(v) for m, v in ares.items()},
        "matched_are_mean": {m: statistics.mean(v) for m, v in matched_ares.items()},
        "ttest_are_hk_vs_cms": paired_ttest(ares["HeavyKeeper"], ares["CMS-MinHeap"]),
        "ttest_are_hk_vs_ss": paired_ttest(ares["HeavyKeeper"], ares["Space-Saving"]),
        "ttest_f1_hk_vs_cms": paired_ttest(f1s["HeavyKeeper"], f1s["CMS-MinHeap"]),
        "ttest_f1_hk_vs_ss": paired_ttest(f1s["HeavyKeeper"], f1s["Space-Saving"]),
    }
    hk_beats_cms = res["are_mean"]["HeavyKeeper"] < res["are_mean"]["CMS-MinHeap"] and res["ttest_are_hk_vs_cms"]["sig"]
    hk_beats_ss = res["are_mean"]["HeavyKeeper"] < res["are_mean"]["Space-Saving"] and res["ttest_are_hk_vs_ss"]["sig"]
    verdict = "成立" if (hk_beats_cms and hk_beats_ss) else ("有条件成立" if hk_beats_cms else "已否证")
    res["verdict"] = verdict
    Path("results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = ["HeavyKeeper", "Space-Saving", "CMS-MinHeap"]
    colors = ["#2563eb", "#059669", "#dc2626"]
    x = range(len(methods))
    f1_m = [res["f1_mean"][m] * 100 for m in methods]
    f1_s = [res["f1_sd"][m] * 100 for m in methods]
    b1 = axes[0].bar(x, f1_m, yerr=f1_s, capsize=5, color=colors, alpha=0.88, width=0.55)
    axes[0].set_xticks(list(x))
    axes[0].set_xticklabels(methods, fontsize=9)
    axes[0].set_ylabel("Top-20 F1 Accuracy (%) — Higher is Better")
    axes[0].set_title("Top-K Identification F1", fontsize=11, fontweight="bold")
    axes[0].set_ylim(0, 115)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    for b, m, s in zip(b1, f1_m, f1_s):
        axes[0].text(b.get_x() + b.get_width() / 2, m + s + 2.0, f"{m:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    are_m = [res["are_mean"][m] * 100 for m in methods]
    are_s = [res["are_sd"][m] * 100 for m in methods]
    b2 = axes[1].bar(x, are_m, yerr=are_s, capsize=5, color=colors, alpha=0.88, width=0.55)
    axes[1].set_xticks(list(x))
    axes[1].set_xticklabels(methods, fontsize=9)
    axes[1].set_ylabel("Average Relative Error (%) — Lower is Better")
    axes[1].set_title("Top-K Frequency ARE (Full Top-20)", fontsize=11, fontweight="bold")
    ymax2 = max(m + s for m, s in zip(are_m, are_s)) * 1.25 + 5.0
    axes[1].set_ylim(0, ymax2)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    for b, m, s in zip(b2, are_m, are_s):
        axes[1].text(b.get_x() + b.get_width() / 2, m + s + ymax2 * 0.02, f"{m:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"P15: Heavy-Hitter Top-20 Benchmark (Zipf 1.2, Budget=64, 12 Seeds) | Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig("benchmark_plot.png")
    plt.close(fig)
    print(f"P15 DONE verdict={verdict} F1={res['f1_mean']} ARE={res['are_mean']} matched_ARE={res['matched_are_mean']}")


if __name__ == "__main__":
    main()
