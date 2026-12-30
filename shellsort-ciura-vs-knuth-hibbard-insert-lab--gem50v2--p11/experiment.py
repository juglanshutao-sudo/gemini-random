#!/usr/bin/env python3
"""
Batch 50 - P11: Shellsort Ciura Gap Sequence vs Knuth, Hibbard, and Standard Insertion Sort.
12-seed reproducible benchmark (seeds 5001..5012) counting exact element comparisons & shifts on n=4,000.
"""
import argparse, json, math, pathlib, random, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def shellsort_counted(arr, gaps):
    a = list(arr)
    n = len(a)
    cmps = 0
    moves = 0
    for gap in gaps:
        if gap >= n:
            continue
        for i in range(gap, n):
            temp = a[i]
            j = i
            while j >= gap:
                cmps += 1
                if a[j - gap] > temp:
                    a[j] = a[j - gap]
                    moves += 1
                    j -= gap
                else:
                    break
            a[j] = temp
            moves += 1
    return a, cmps, moves


def ciura_gaps(n):
    base = [1, 4, 10, 23, 57, 132, 301, 701, 1750]
    while base[-1] * 2.25 < n:
        base.append(int(round(base[-1] * 2.25)))
    return [g for g in reversed(base) if g < n]


def knuth_gaps(n):
    g, seq = 1, []
    while g < n:
        seq.append(g)
        g = 3 * g + 1
    return list(reversed(seq))


def hibbard_gaps(n):
    k, seq = 1, []
    while (1 << k) - 1 < n:
        seq.append((1 << k) - 1)
        k += 1
    return list(reversed(seq))


def paired_t_test(a, b):
    d = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(d)
    mean_d = float(np.mean(d))
    std_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (std_d / math.sqrt(n)) if std_d > 0 else (float("inf") if mean_d != 0 else 0.0)
    return mean_d, std_d, t_stat


def generate_array(n, regime, rng):
    if regime == "R1_Random_Uniform":
        return [rng.random() for _ in range(n)]
    elif regime == "R2_Nearly_Sorted_95":
        a = list(range(n))
        # Swap 2.5% of pairs -> ~95% in order, local disorder
        for _ in range(int(0.025 * n)):
            i = rng.randint(0, n - 2)
            j = min(n - 1, i + rng.randint(1, 5))
            a[i], a[j] = a[j], a[i]
        return a
    elif regime == "R3_Reverse_Perturbed":
        a = list(range(n, 0, -1))
        for _ in range(int(0.05 * n)):
            i, j = rng.randint(0, n - 1), rng.randint(0, n - 1)
            a[i], a[j] = a[j], a[i]
        return a
    raise ValueError(regime)


def run_benchmark(out_dir: pathlib.Path):
    n = 4000
    seeds = list(range(5001, 5013))
    regimes = ["R1_Random_Uniform", "R2_Nearly_Sorted_95", "R3_Reverse_Perturbed"]
    methods = [
        ("Ciura", ciura_gaps(n)),
        ("Knuth", knuth_gaps(n)),
        ("Hibbard", hibbard_gaps(n)),
        ("Insertion", [1]),
    ]
    raw = {r: {m: {"cmps": [], "moves": [], "time_ms": []} for m, _ in methods} for r in regimes}

    for r_idx, regime in enumerate(regimes):
        for seed in seeds:
            rng = random.Random(seed * 100 + r_idx)
            arr = generate_array(n, regime, rng)
            expected = sorted(arr)
            for m_name, gaps in methods:
                t0 = time.perf_counter()
                out_arr, cmps, moves = shellsort_counted(arr, gaps)
                t_ms = (time.perf_counter() - t0) * 1000.0
                assert out_arr == expected
                raw[regime][m_name]["cmps"].append(cmps)
                raw[regime][m_name]["moves"].append(moves)
                raw[regime][m_name]["time_ms"].append(t_ms)

    summary = {}
    stats = {}
    for regime in regimes:
        summary[regime] = {}
        for m_name, _ in methods:
            d = raw[regime][m_name]
            summary[regime][m_name] = {
                "mean_cmps": round(float(np.mean(d["cmps"])), 1),
                "std_cmps": round(float(np.std(d["cmps"], ddof=1)), 1),
                "cmps_per_nlogn": round(float(np.mean(d["cmps"])) / (n * math.log2(n)), 3),
                "mean_moves": round(float(np.mean(d["moves"])), 1),
                "mean_time_ms": round(float(np.mean(d["time_ms"])), 2),
                "floor_censored_count": 0,
            }
        md_k, _, t_k = paired_t_test(raw[regime]["Ciura"]["cmps"], raw[regime]["Knuth"]["cmps"])
        md_h, _, t_h = paired_t_test(raw[regime]["Ciura"]["cmps"], raw[regime]["Hibbard"]["cmps"])
        md_i, _, t_i = paired_t_test(raw[regime]["Ciura"]["cmps"], raw[regime]["Insertion"]["cmps"])
        stats[regime] = {
            "red_vs_knuth_pct": round(100.0 * (1.0 - summary[regime]["Ciura"]["mean_cmps"] / summary[regime]["Knuth"]["mean_cmps"]), 2),
            "t_ciura_vs_knuth": round(t_k, 3),
            "ciura_beats_knuth": abs(t_k) > 2.201 and md_k < 0,
            "red_vs_hibbard_pct": round(100.0 * (1.0 - summary[regime]["Ciura"]["mean_cmps"] / summary[regime]["Hibbard"]["mean_cmps"]), 2),
            "t_ciura_vs_hibbard": round(t_h, 3),
            "ciura_beats_hibbard": abs(t_h) > 2.201 and md_h < 0,
            "t_ciura_vs_insertion": round(t_i, 3),
            "insertion_beats_ciura": abs(t_i) > 2.201 and md_i > 0,
        }

    r1_ok = stats["R1_Random_Uniform"]["ciura_beats_knuth"] and stats["R1_Random_Uniform"]["ciura_beats_hibbard"]
    r2_ins_wins = stats["R2_Nearly_Sorted_95"]["insertion_beats_ciura"]
    r3_ok = stats["R3_Reverse_Perturbed"]["ciura_beats_knuth"]

    if r1_ok and r3_ok and not r2_ins_wins:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif r1_ok and (r2_ins_wins or not r3_ok):
        verdict, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif r1_ok or r3_ok:
        verdict, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict, verdict_en = "已否证", "REFUTED"

    results = {
        "batch": "20261231-gem-50v2",
        "project": "P11",
        "n": n,
        "seeds": seeds,
        "gaps": {m: g for m, g in methods},
        "summary": summary,
        "paired_t_tests_df11_tcrit2_201": stats,
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot: Comparisons in thousands (log-scale for R1/R3 where Insertion is ~4M vs ~70k? Use log y-axis for R1/R3, linear for R2!)
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), dpi=160)
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    titles = [
        "R1: Random Uniform (n=4000, log)",
        "R2: Nearly Sorted 95% (n=4000)",
        "R3: Reverse Perturbed (n=4000, log)",
    ]
    m_names = [m for m, _ in methods]
    for idx_ax, (ax, regime, title) in enumerate(zip(axes, regimes, titles)):
        x = np.arange(len(m_names))
        vals = [summary[regime][m]["mean_cmps"] / 1000.0 for m in m_names]
        bars = ax.bar(x, vals, color=colors, width=0.62, edgecolor="#1e293b", linewidth=0.8)
        ax.set_title(title, fontsize=10.6, fontweight="bold", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(m_names, fontsize=9.2)
        ax.set_ylabel("Comparisons (thousands)", fontsize=9.2)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        if idx_ax in (0, 2):
            ax.set_yscale("log")
            ax.set_ylim(10, max(vals) * 2.8)
            for bar, v in zip(bars, vals):
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    v * 1.18,
                    f"{v:.1f}k" if v < 1000 else f"{v/1000:.2f}M",
                    ha="center", va="bottom",
                    color="#0f172a", fontsize=8.5, fontweight="bold"
                )
        else:
            ax.margins(y=0.18)
            mx = max(vals)
            for bar, v in zip(bars, vals):
                h = bar.get_height()
                if h >= mx * 0.25:
                    ax.text(bar.get_x() + bar.get_width() / 2.0, h * 0.5, f"{v:.1f}k", ha="center", va="center", color="white", fontsize=8.8, fontweight="bold")
                else:
                    ax.text(bar.get_x() + bar.get_width() / 2.0, h + mx * 0.03, f"{v:.1f}k", ha="center", va="bottom", color="#0f172a", fontsize=8.5, fontweight="bold")
    fig.suptitle(f"Shellsort Ciura vs Knuth, Hibbard & Insertion Sort (n=4,000, 12 Seeds) — Verdict: {verdict_en}", fontsize=12.0, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.parse_args()
    out = pathlib.Path(__file__).resolve().parent
    res = run_benchmark(out)
    print(json.dumps({"verdict": res["verdict"], "verdict_en": res["verdict_en"], "summary": res["summary"], "stats": res["paired_t_tests_df11_tcrit2_201"]}, indent=2, ensure_ascii=False))
