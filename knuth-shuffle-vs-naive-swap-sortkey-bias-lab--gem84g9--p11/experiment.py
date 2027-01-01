#!/usr/bin/env python3
"""P11: Knuth (Fisher-Yates) Shuffle vs Naive Swap, Sort-by-Random-Key & Sattolo Bias/Speed Benchmark (V3)."""
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [8401 + i for i in range(12)]
T_CRIT_DF11 = 2.201
CHI2_CRIT_DF23 = 35.1725
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}


def paired_t_df11(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def knuth_shuffle(arr, rng):
    a = list(arr)
    for i in range(len(a) - 1, 0, -1):
        j = rng.randint(0, i)
        a[i], a[j] = a[j], a[i]
    return a


def naive_swap_shuffle(arr, rng):
    a = list(arr)
    n = len(a)
    for i in range(n):
        j = rng.randint(0, n - 1)
        a[i], a[j] = a[j], a[i]
    return a


def sortkey_shuffle(arr, rng):
    keys = [rng.random() for _ in range(len(arr))]
    return [x for _, x in sorted(zip(keys, arr), key=lambda p: p[0])]


def sattolo_shuffle(arr, rng):
    a = list(arr)
    for i in range(len(a) - 1, 0, -1):
        j = rng.randint(0, i - 1)
        a[i], a[j] = a[j], a[i]
    return a


def verify_edge_cases():
    rng = random.Random(12345)
    for fn in (knuth_shuffle, naive_swap_shuffle, sortkey_shuffle, sattolo_shuffle):
        assert fn([], rng) == []
        assert fn([42], rng) == [42]
        assert sorted(fn([1, 2], rng)) == [1, 2]
        assert sorted(fn([1, 1, 2, 2], rng)) == [1, 1, 2, 2]
    assert sattolo_shuffle([0, 1], rng) == [1, 0]


def run_experiment():
    verify_edge_cases()
    algos = [
        ("knuth", knuth_shuffle),
        ("naive_swap", naive_swap_shuffle),
        ("sortkey", sortkey_shuffle),
        ("sattolo", sattolo_shuffle),
    ]
    algo_names = [k for k, _ in algos]
    algo_idx = {k: i for i, (k, _) in enumerate(algos)}

    tvd_n4 = {k: [] for k in algo_names}
    chi2_n4 = {k: [] for k in algo_names}
    fixed_pt_n20 = {k: [] for k in algo_names}
    time_n5000_ms = {k: [] for k in algo_names}

    trials_n4 = 24000
    expected_n4 = trials_n4 / 24.0
    base4 = [0, 1, 2, 3]
    base20 = list(range(20))
    base5000 = list(range(5000))

    # Warmup pass before timing
    warm_rng = random.Random(999)
    for _, fn in algos:
        fn(base5000, warm_rng)

    for seed in SEEDS:
        order = list(algos)
        random.Random(seed * 7 + 3).shuffle(order)
        for name, fn in order:
            # Explicit per-algorithm index eliminates len(name) seed collisions
            rng = random.Random(seed * 100 + algo_idx[name])
            counts = {}
            for _ in range(trials_n4):
                p = tuple(fn(base4, rng))
                counts[p] = counts.get(p, 0) + 1
            all_perms_cnt = list(counts.values()) + [0] * (24 - len(counts))
            tvd = 0.5 * sum(abs(c / trials_n4 - 1.0 / 24.0) for c in all_perms_cnt)
            chi2 = sum((c - expected_n4) ** 2 / expected_n4 for c in all_perms_cnt)
            tvd_n4[name].append(tvd)
            chi2_n4[name].append(chi2)

            fp_total = 0
            for _ in range(500):
                p20 = fn(base20, rng)
                fp_total += sum(1 for i, v in enumerate(p20) if i == v)
            fixed_pt_n20[name].append(fp_total / 500.0)

            # Runtime on n=5000 (average of 10 repeats)
            t0 = time.perf_counter()
            for _ in range(10):
                fn(base5000, rng)
            dt_ms = (time.perf_counter() - t0) * 1000.0 / 10.0
            time_n5000_ms[name].append(dt_ms)

    def stats(xs):
        m = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
        return {"mean": round(m, 6), "std": round(sd, 6)}

    t_tvd_vs_naive = paired_t_df11(tvd_n4["naive_swap"], tvd_n4["knuth"])
    t_tvd_vs_sattolo = paired_t_df11(tvd_n4["sattolo"], tvd_n4["knuth"])
    t_time_vs_sortkey = paired_t_df11(time_n5000_ms["sortkey"], time_n5000_ms["knuth"])

    knuth_unbiased = stats(tvd_n4["knuth"])["mean"] < 0.02 and stats(chi2_n4["knuth"])["mean"] < CHI2_CRIT_DF23
    naive_biased = t_tvd_vs_naive["significant"] and stats(tvd_n4["naive_swap"])["mean"] > 5 * stats(tvd_n4["knuth"])["mean"]
    faster_than_sortkey = t_time_vs_sortkey["significant"] and t_time_vs_sortkey["mean_diff"] > 0

    if knuth_unbiased and naive_biased and faster_than_sortkey:
        verdict = "成立"
    elif knuth_unbiased and naive_biased:
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    out = {
        "seeds": SEEDS,
        "repeats_per_seed_n5000": 10,
        "verdict": verdict,
        "summary": {
            name: {
                "tvd_n4": stats(tvd_n4[name]),
                "chi2_n4": stats(chi2_n4[name]),
                "fixed_points_n20": stats(fixed_pt_n20[name]),
                "time_n5000_ms": stats(time_n5000_ms[name]),
            }
            for name in algo_names
        },
        "paired_t_tests_df11": {
            "naive_swap_minus_knuth_tvd": t_tvd_vs_naive,
            "sattolo_minus_knuth_tvd": t_tvd_vs_sattolo,
            "sortkey_minus_knuth_time_ms": t_time_vs_sortkey,
        },
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    names = ["Knuth\n(Fisher-Yates)", "Sort-Key\nO(n log n)", "Naive Swap\n(Biased)", "Sattolo\n(Derangement)"]
    keys = ["knuth", "sortkey", "naive_swap", "sattolo"]
    colors = ["#2ea043", "#58a6ff", "#f85149", "#d29922"]

    means = [out["summary"][k]["tvd_n4"]["mean"] for k in keys]
    stds = [out["summary"][k]["tvd_n4"]["std"] for k in keys]
    axes[0].bar(names, means, yerr=stds, color=colors, capsize=4, edgecolor="#222")
    axes[0].set_title("Permutation TVD on n=4 (24k trials/seed)")
    axes[0].set_ylabel("Total Variation Distance (lower = unbiased)")
    axes[0].grid(axis="y", alpha=0.3)

    means2 = [out["summary"][k]["fixed_points_n20"]["mean"] for k in keys]
    stds2 = [out["summary"][k]["fixed_points_n20"]["std"] for k in keys]
    axes[1].bar(names, means2, yerr=stds2, color=colors, capsize=4, edgecolor="#222")
    axes[1].axhline(1.0, color="#111", linestyle="--", linewidth=1.2, label="Uniform Theory (1.0)")
    axes[1].set_title("Mean Fixed Points on n=20")
    axes[1].set_ylabel("Expected Fixed Points")
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="y", alpha=0.3)

    means3 = [out["summary"][k]["time_n5000_ms"]["mean"] for k in keys]
    stds3 = [out["summary"][k]["time_n5000_ms"]["std"] for k in keys]
    axes[2].bar(names, means3, yerr=stds3, color=colors, capsize=4, edgecolor="#222")
    axes[2].set_title("Runtime on n=5,000 (ms, 10x12 seeds)")
    axes[2].set_ylabel("Time per Shuffle (ms)")
    axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P11 Shuffle Uniformity & Speed Lab (12 Seeds, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close(fig)

    print(f"P11 DONE (V3) | Verdict={verdict} | Knuth TVD={out['summary']['knuth']['tvd_n4']['mean']:.5f} (chi2={out['summary']['knuth']['chi2_n4']['mean']:.2f}), "
          f"Naive TVD={out['summary']['naive_swap']['tvd_n4']['mean']:.5f}, "
          f"Knuth={out['summary']['knuth']['time_n5000_ms']['mean']:.2f}ms vs SortKey={out['summary']['sortkey']['time_n5000_ms']['mean']:.2f}ms "
          f"(t={t_time_vs_sortkey['t_stat']:.2f})")


if __name__ == "__main__":
    run_experiment()
