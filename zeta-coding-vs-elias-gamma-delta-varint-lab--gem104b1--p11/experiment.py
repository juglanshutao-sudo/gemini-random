#!/usr/bin/env python3
"""Boldi-Vigna Zeta Coding (k=3) vs Elias Gamma / Delta / LEB128 Varint (Batch 104 P11)."""
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(12))
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def bits_elias_gamma(x: int) -> int:
    # x >= 1
    b = x.bit_length() - 1
    return 2 * b + 1


def bits_elias_delta(x: int) -> int:
    # x >= 1
    n = x.bit_length()
    return bits_elias_gamma(n) + (n - 1)


def bits_leb128(x: int) -> int:
    # x >= 1, 7 bits per byte
    n = x.bit_length()
    return ((n + 6) // 7) * 8


def bits_zeta_k(x: int, k: int = 3) -> int:
    # Boldi & Vigna (2005) Zeta_k coding for x >= 1
    # h = floor(floor(log2(x)) / k), unary(h+1) + truncated binary in [2^(hk), 2^((h+1)k) - 1]
    bl = x.bit_length() - 1
    h = bl // k
    low = 1 << (h * k)
    span = (1 << ((h + 1) * k)) - low  # = (2^k - 1) * 2^(hk)
    # Minimal binary code of (x - low) in [0, span - 1]
    m = span.bit_length() - 1
    thresh = (1 << (m + 1)) - span
    v = x - low
    tb = m if v < thresh else m + 1
    return (h + 1) + tb


def gen_zipf(rng: random.Random, n: int, alpha: float = 1.25, vmax: int = 10000) -> list:
    # Rejection / inverse-CDF discrete power law on [1, vmax]
    weights = [i ** (-alpha) for i in range(1, vmax + 1)]
    cdf = []
    acc = 0.0
    for w in weights:
        acc += w
        cdf.append(acc)
    import bisect
    out = []
    for _ in range(n):
        u = rng.random() * acc
        out.append(bisect.bisect_left(cdf, u) + 1)
    return out


def gen_geometric(rng: random.Random, n: int, p: float = 0.35) -> list:
    out = []
    for _ in range(n):
        u = max(1e-12, rng.random())
        out.append(int(math.floor(math.log(u) / math.log(1.0 - p))) + 1)
    return out


def gen_uniform(rng: random.Random, n: int, hi: int = 1024) -> list:
    return [rng.randint(1, hi) for _ in range(n)]


def paired_t(a: list, b: list) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}


def main():
    # Correctness sanity check on Zeta(k=3) Kraft sum over [1, 1024]
    kraft = sum(2.0 ** (-bits_zeta_k(x, 3)) for x in range(1, 2048))
    assert kraft <= 1.0 + 1e-9, f"Kraft inequality violated: {kraft}"

    workloads = {
        "zipf_1.25": lambda r: gen_zipf(r, 8000, 1.25, 4096),
        "geometric_0.35": lambda r: gen_geometric(r, 8000, 0.35),
        "uniform_1024": lambda r: gen_uniform(r, 8000, 1024),
    }
    codecs = {
        "Zeta(k=3)": lambda x: bits_zeta_k(x, 3),
        "Elias-Gamma": bits_elias_gamma,
        "Elias-Delta": bits_elias_delta,
        "LEB128-Varint": bits_leb128,
    }

    summary = {}
    for wname, gen in workloads.items():
        per_codec = {c: [] for c in codecs}
        for seed in SEEDS:
            rng = random.Random(10411 + seed * 31)
            data = gen(rng)
            for cname, fn in codecs.items():
                avg_bits = sum(fn(x) for x in data) / len(data)
                per_codec[cname].append(avg_bits)
        stats = {}
        for cname, vals in per_codec.items():
            mean = sum(vals) / len(vals)
            std = math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1))
            stats[cname] = {"mean_bpi": round(mean, 4), "std_bpi": round(std, 4)}
        tests = {}
        for base in ("Elias-Gamma", "Elias-Delta", "LEB128-Varint"):
            tests[f"Zeta_vs_{base}"] = paired_t(per_codec["Zeta(k=3)"], per_codec[base])
        summary[wname] = {"stats": stats, "paired_t": tests}

    # Evaluate hypothesis: Zeta(k=3) wins on Zipf(1.25) vs all 3 baselines, check if it wins everywhere
    zipf_wins_all = all(
        summary["zipf_1.25"]["paired_t"][f"Zeta_vs_{b}"]["significant"]
        and summary["zipf_1.25"]["paired_t"][f"Zeta_vs_{b}"]["mean_diff"] < 0
        for b in ("Elias-Gamma", "Elias-Delta", "LEB128-Varint")
    )
    geo_wins_all = all(
        summary["geometric_0.35"]["paired_t"][f"Zeta_vs_{b}"]["significant"]
        and summary["geometric_0.35"]["paired_t"][f"Zeta_vs_{b}"]["mean_diff"] < 0
        for b in ("Elias-Gamma", "Elias-Delta", "LEB128-Varint")
    )
    unif_wins_all = all(
        summary["uniform_1024"]["paired_t"][f"Zeta_vs_{b}"]["significant"]
        and summary["uniform_1024"]["paired_t"][f"Zeta_vs_{b}"]["mean_diff"] < 0
        for b in ("Elias-Gamma", "Elias-Delta", "LEB128-Varint")
    )
    if zipf_wins_all and not (geo_wins_all and unif_wins_all):
        verdict = "有条件成立"
    elif zipf_wins_all and geo_wins_all and unif_wins_all:
        verdict = "成立"
    elif zipf_wins_all or unif_wins_all:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "zeta-coding-vs-elias-gamma-delta-varint-lab--gem104b1--p11",
        "seeds": len(SEEDS),
        "t_crit_df11": T_CRIT_11,
        "kraft_sum_2047": round(kraft, 6),
        "verdict": verdict,
        "zipf_wins_all": zipf_wins_all,
        "geo_wins_all": geo_wins_all,
        "unif_wins_all": unif_wins_all,
        "workloads": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # Plot 2-panel comparison
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
    w_keys = ["zipf_1.25", "geometric_0.35", "uniform_1024"]
    w_labels = ["Zipf (α=1.25)", "Geometric (p=0.35)", "Uniform [1,1024]"]
    c_names = ["Zeta(k=3)", "Elias-Gamma", "Elias-Delta", "LEB128-Varint"]
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    x = np.arange(len(w_keys))
    width = 0.19

    ax = axes[0]
    for i, cname in enumerate(c_names):
        means = [summary[w]["stats"][cname]["mean_bpi"] for w in w_keys]
        stds = [summary[w]["stats"][cname]["std_bpi"] for w in w_keys]
        bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=3, label=cname, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
        for b, m in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, m + 0.35, f"{m:.2f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", rotation=0)
    ax.set_xticks(x)
    ax.set_xticklabels(w_labels, fontsize=9)
    ax.set_ylabel("Mean Bits per Integer (lower is better)", fontsize=9)
    ax.set_title("Universal Integer Code Compression (12 Seeds)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(summary[w]["stats"][c]["mean_bpi"] for w in w_keys for c in c_names) * 1.2)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8, loc="upper left")

    # Right panel: Bits saved by Zeta(k=3) relative to Elias-Delta across workloads
    ax2 = axes[1]
    deltas = [summary[w]["stats"]["Elias-Delta"]["mean_bpi"] - summary[w]["stats"]["Zeta(k=3)"]["mean_bpi"] for w in w_keys]
    gammas = [summary[w]["stats"]["Elias-Gamma"]["mean_bpi"] - summary[w]["stats"]["Zeta(k=3)"]["mean_bpi"] for w in w_keys]
    w2 = 0.32
    b1 = ax2.bar(x - w2 / 2, gammas, w2, label="Saved vs Elias-Gamma", color="#10b981", edgecolor="#0f172a", linewidth=0.6)
    b2 = ax2.bar(x + w2 / 2, deltas, w2, label="Saved vs Elias-Delta", color="#f59e0b", edgecolor="#0f172a", linewidth=0.6)
    ax2.axhline(0, color="#0f172a", linewidth=0.9)
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            va = "bottom" if h >= 0 else "top"
            off = 0.08 if h >= 0 else -0.08
            ax2.text(b.get_x() + b.get_width() / 2, h + off, f"{h:+.2f}", ha="center", va=va, fontsize=8, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(w_labels, fontsize=9)
    ax2.set_ylabel("Bits/Int Saved by Zeta(k=3) (>0 = Zeta wins)", fontsize=9)
    ax2.set_title(f"Zeta(k=3) Net Bit Advantage — Verdict: {VERDICT_EN[verdict]}", fontsize=10.5, fontweight="bold")
    ymin = min(min(deltas), min(gammas), 0) - 0.8
    ymax = max(max(deltas), max(gammas), 0) + 1.0
    ax2.set_ylim(ymin, ymax)
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close()
    print(f"P11 DONE: verdict={verdict}, zipf_wins_all={zipf_wins_all}, geo_wins_all={geo_wins_all}, unif_wins_all={unif_wins_all}")


if __name__ == "__main__":
    main()
