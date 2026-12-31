#!/usr/bin/env python3
"""12-seed reproducible benchmark: Double Hashing vs Linear vs Quadratic vs Separate Chaining."""
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(100, 112))
TABLE_SIZE = 4099  # prime
LOAD_FACTORS = [0.50, 0.70, 0.85, 0.92]
N_QUERIES = 1000
T_CRIT_DF11 = 2.201


def paired_ttest(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(math.sqrt(max(var_d, 0.0)), 4),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant_005": abs(t_stat) > T_CRIT_DF11,
    }


def h1(k, m):
    return ((k * 2654435761) & 0xFFFFFFFF) % m


def h2(k, m):
    # Step size in [1, m-1]
    return 1 + (((k * 2246822519) & 0xFFFFFFFF) % (m - 1))


def bench_open(keys, queries, m, mode):
    tbl = [None] * m
    for k in keys:
        idx0 = h1(k, m)
        step = h2(k, m) if mode == "double" else 1
        for i in range(m):
            if mode == "linear":
                pos = (idx0 + i) % m
            elif mode == "quadratic":
                pos = (idx0 + i * i) % m
            else:
                pos = (idx0 + i * step) % m
            if tbl[pos] is None:
                tbl[pos] = k
                break
        else:
            raise RuntimeError(f"Insert failed for mode={mode}, m={m}")
    total_probes = 0
    for q in queries:
        idx0 = h1(q, m)
        step = h2(q, m) if mode == "double" else 1
        for i in range(m):
            total_probes += 1
            if mode == "linear":
                pos = (idx0 + i) % m
            elif mode == "quadratic":
                pos = (idx0 + i * i) % m
            else:
                pos = (idx0 + i * step) % m
            if tbl[pos] is None or tbl[pos] == q:
                break
    return total_probes / len(queries)


def bench_chaining(keys, queries, m):
    buckets = [[] for _ in range(m)]
    for k in keys:
        buckets[h1(k, m)].append(k)
    total_probes = 0
    for q in queries:
        b = buckets[h1(q, m)]
        total_probes += 1  # bucket access
        for item in b:
            total_probes += 1
            if item == q:
                break
    return total_probes / len(queries)


def main():
    algos = ["DoubleHashing", "LinearProbing", "QuadraticProbing", "SeparateChaining"]
    probes = {lf: {a: [] for a in algos} for lf in LOAD_FACTORS}

    for seed in SEEDS:
        rng = random.Random(seed * 53 + 7)
        # Generate unique keys (mix of random + clustered stride keys)
        max_n = int(TABLE_SIZE * max(LOAD_FACTORS))
        pool = set()
        while len(pool) < max_n + N_QUERIES:
            base = rng.randrange(1, 10**7)
            for j in range(4):
                pool.add(base + j)
        all_keys = list(pool)
        rng.shuffle(all_keys)
        miss_queries = all_keys[max_n : max_n + N_QUERIES]

        for lf in LOAD_FACTORS:
            n = int(TABLE_SIZE * lf)
            ins_keys = all_keys[:n]
            probes[lf]["DoubleHashing"].append(bench_open(ins_keys, miss_queries, TABLE_SIZE, "double"))
            probes[lf]["LinearProbing"].append(bench_open(ins_keys, miss_queries, TABLE_SIZE, "linear"))
            probes[lf]["QuadraticProbing"].append(bench_open(ins_keys, miss_queries, TABLE_SIZE, "quadratic"))
            probes[lf]["SeparateChaining"].append(bench_chaining(ins_keys, miss_queries, TABLE_SIZE))

    summary = {}
    for lf in LOAD_FACTORS:
        summary[f"{lf:.2f}"] = {}
        for a in algos:
            xs = probes[lf][a]
            m = sum(xs) / len(xs)
            s = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
            summary[f"{lf:.2f}"][a] = {"mean_probes": round(m, 3), "std_probes": round(s, 3)}

    t_dh_vs_lin_85 = paired_ttest(probes[0.85]["DoubleHashing"], probes[0.85]["LinearProbing"])
    t_dh_vs_quad_85 = paired_ttest(probes[0.85]["DoubleHashing"], probes[0.85]["QuadraticProbing"])
    t_dh_vs_chain_85 = paired_ttest(probes[0.85]["DoubleHashing"], probes[0.85]["SeparateChaining"])
    red_vs_lin_pct = (1.0 - summary["0.85"]["DoubleHashing"]["mean_probes"] / summary["0.85"]["LinearProbing"]["mean_probes"]) * 100.0

    cond1 = red_vs_lin_pct >= 60.0 and t_dh_vs_lin_85["significant_005"] and t_dh_vs_lin_85["mean_diff"] < 0
    cond2 = (summary["0.85"]["DoubleHashing"]["mean_probes"] < summary["0.85"]["QuadraticProbing"]["mean_probes"]) and (summary["0.85"]["DoubleHashing"]["mean_probes"] < summary["0.85"]["SeparateChaining"]["mean_probes"])
    if cond1 and cond2:
        verdict = "成立"
    elif cond1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "experiment": "Double Hashing vs Linear vs Quadratic vs Separate Chaining (m=4099, 12 seeds, unsuccessful lookups)",
        "table_size": TABLE_SIZE,
        "seeds": SEEDS,
        "summary": summary,
        "metrics": {
            "dh_vs_linear_reduction_at_085_pct": round(red_vs_lin_pct, 2),
        },
        "paired_tests": {
            "dh_vs_linear_085": t_dh_vs_lin_85,
            "dh_vs_quadratic_085": t_dh_vs_quad_85,
            "dh_vs_chaining_085": t_dh_vs_chain_85,
        },
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    colors = {"DoubleHashing": "#2563eb", "LinearProbing": "#ef4444", "QuadraticProbing": "#f59e0b", "SeparateChaining": "#10b981"}
    for a in algos:
        ys = [summary[f"{lf:.2f}"][a]["mean_probes"] for lf in LOAD_FACTORS]
        es = [summary[f"{lf:.2f}"][a]["std_probes"] for lf in LOAD_FACTORS]
        axes[0].errorbar([f"{lf:.2f}" for lf in LOAD_FACTORS], ys, yerr=es, marker="o", capsize=4, linewidth=2, label=a, color=colors[a])
    axes[0].set_title("Unsuccessful Search Probes vs Load Factor α", fontsize=10.5, fontweight="bold", pad=10)
    axes[0].set_xlabel("Load Factor α", fontsize=9.5)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Mean Probes per Miss (± SD, log scale)", fontsize=9.5)
    axes[0].grid(which="both", linestyle="--", alpha=0.35)
    axes[0].legend(fontsize=8.5)

    vals85 = [summary["0.85"][a]["mean_probes"] for a in algos]
    errs85 = [summary["0.85"][a]["std_probes"] for a in algos]
    bars = axes[1].bar(algos, vals85, yerr=errs85, capsize=4, color=[colors[a] for a in algos], edgecolor="#1e293b", linewidth=0.8)
    axes[1].set_title("High Load Factor Comparison (α = 0.85, 12 Seeds)", fontsize=10.5, fontweight="bold", pad=10)
    axes[1].set_ylabel("Mean Probes per Miss (± SD)", fontsize=9.5)
    top85 = max(v + e for v, e in zip(vals85, errs85))
    axes[1].set_ylim(0, top85 * 1.20)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    axes[1].tick_params(axis="x", labelsize=8.5)
    for b, v, e in zip(bars, vals85, errs85):
        axes[1].text(b.get_x() + b.get_width()/2, v + e + top85*0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"Hash Probing Strategies (m=4099, 12 Seeds) | DH vs Linear @0.85 = -{red_vs_lin_pct:.1f}%", fontsize=11.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict} @0.85 DH={summary['0.85']['DoubleHashing']['mean_probes']} Lin={summary['0.85']['LinearProbing']['mean_probes']} Quad={summary['0.85']['QuadraticProbing']['mean_probes']} Chain={summary['0.85']['SeparateChaining']['mean_probes']} red={red_vs_lin_pct:.1f}%")


if __name__ == "__main__":
    main()
