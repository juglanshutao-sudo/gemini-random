#!/usr/bin/env python3
"""Berry-Ravindran 2-Char Shift vs BMH / KMP / Naive String Matching (Batch 104 P12)."""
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


def search_naive(text: str, pat: str):
    n, m = len(text), len(pat)
    comps = 0
    hits = []
    for i in range(n - m + 1):
        j = 0
        while j < m:
            comps += 1
            if text[i + j] != pat[j]:
                break
            j += 1
        if j == m:
            hits.append(i)
    return hits, comps


def search_kmp(text: str, pat: str):
    n, m = len(text), len(pat)
    lps = [0] * m
    k = 0
    for i in range(1, m):
        while k > 0 and pat[k] != pat[i]:
            k = lps[k - 1]
        if pat[k] == pat[i]:
            k += 1
        lps[i] = k
    comps = 0
    hits = []
    j = 0
    for i in range(n):
        while j > 0:
            comps += 1
            if text[i] == pat[j]:
                j += 1
                break
            j = lps[j - 1]
        else:
            comps += 1
            if text[i] == pat[0]:
                j = 1
        if j == m:
            hits.append(i - m + 1)
            j = lps[j - 1]
    return hits, comps


def search_bmh(text: str, pat: str, alphabet: str):
    n, m = len(text), len(pat)
    shift = {c: m for c in alphabet}
    for i in range(m - 1):
        shift[pat[i]] = m - 1 - i
    comps = 0
    hits = []
    i = 0
    while i <= n - m:
        j = m - 1
        while j >= 0:
            comps += 1
            if text[i + j] != pat[j]:
                break
            j -= 1
        if j < 0:
            hits.append(i)
        i += shift.get(text[i + m - 1], m)
    return hits, comps


def search_berry_ravindran(text: str, pat: str, alphabet: str):
    n, m = len(text), len(pat)
    # BR 2-character bad-character shift table on (text[i+m], text[i+m+1])
    br = {(a, b): m + 2 for a in alphabet for b in alphabet}
    for a in alphabet:
        br[(a, pat[0])] = m + 1
    for j in range(m - 1):
        br[(pat[j], pat[j + 1])] = m - j
    for b in alphabet:
        br[(pat[m - 1], b)] = 1
    comps = 0
    hits = []
    i = 0
    while i <= n - m:
        j = 0
        while j < m:
            comps += 1
            if text[i + j] != pat[j]:
                break
            j += 1
        if j == m:
            hits.append(i)
        if i + m + 1 < n:
            i += br.get((text[i + m], text[i + m + 1]), m + 2)
        elif i + m < n:
            i += 1
        else:
            break
    return hits, comps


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
    workloads = {
        "dna_sigma4_m12": ("ACGT", 12),
        "binary_sigma2_m12": ("01", 12),
        "ascii_sigma26_m12": ("abcdefghijklmnopqrstuvwxyz", 12),
    }
    algos = ["Berry-Ravindran", "BMH", "KMP", "Naive"]
    summary = {}
    for wname, (alpha, m) in workloads.items():
        per_algo = {a: [] for a in algos}
        for seed in SEEDS:
            rng = random.Random(10412 + seed * 43)
            text = "".join(rng.choice(alpha) for _ in range(12000))
            pat = "".join(rng.choice(alpha) for _ in range(m))
            h_nv, c_nv = search_naive(text, pat)
            h_kmp, c_kmp = search_kmp(text, pat)
            h_bmh, c_bmh = search_bmh(text, pat, alpha)
            h_br, c_br = search_berry_ravindran(text, pat, alpha)
            assert h_nv == h_kmp == h_bmh == h_br, f"Mismatch on {wname} seed={seed}"
            per_algo["Naive"].append(c_nv / len(text))
            per_algo["KMP"].append(c_kmp / len(text))
            per_algo["BMH"].append(c_bmh / len(text))
            per_algo["Berry-Ravindran"].append(c_br / len(text))
        stats = {}
        for a, vals in per_algo.items():
            mean = sum(vals) / len(vals)
            std = math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1))
            stats[a] = {"mean_cmp_per_char": round(mean, 4), "std_cmp_per_char": round(std, 4)}
        tests = {f"BR_vs_{b}": paired_t(per_algo["Berry-Ravindran"], per_algo[b]) for b in ("BMH", "KMP", "Naive")}
        summary[wname] = {"stats": stats, "paired_t": tests}

    dna_wins = all(summary["dna_sigma4_m12"]["paired_t"][f"BR_vs_{b}"]["significant"] and summary["dna_sigma4_m12"]["paired_t"][f"BR_vs_{b}"]["mean_diff"] < 0 for b in ("BMH", "KMP", "Naive"))
    bin_wins = all(summary["binary_sigma2_m12"]["paired_t"][f"BR_vs_{b}"]["significant"] and summary["binary_sigma2_m12"]["paired_t"][f"BR_vs_{b}"]["mean_diff"] < 0 for b in ("BMH", "KMP", "Naive"))
    asc_wins = all(summary["ascii_sigma26_m12"]["paired_t"][f"BR_vs_{b}"]["significant"] and summary["ascii_sigma26_m12"]["paired_t"][f"BR_vs_{b}"]["mean_diff"] < 0 for b in ("BMH", "KMP", "Naive"))

    if dna_wins and bin_wins and asc_wins:
        verdict = "成立"
    elif dna_wins or bin_wins:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    out = {
        "project": "berry-ravindran-vs-bmh-kmp-naive-string-lab--gem104b1--p12",
        "seeds": len(SEEDS),
        "t_crit_df11": T_CRIT_11,
        "verdict": verdict,
        "dna_wins": dna_wins,
        "bin_wins": bin_wins,
        "asc_wins": asc_wins,
        "preprocessing_note": "Berry-Ravindran builds a 2D shift table of size O(|Σ|^2) before scanning; comparisons reported are text-scan comparisons per character (excluding preprocessing).",
        "workloads": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
    w_keys = ["binary_sigma2_m12", "dna_sigma4_m12", "ascii_sigma26_m12"]
    w_labels = ["Binary (|Σ|=2)", "DNA (|Σ|=4)", "ASCII (|Σ|=26)"]
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    x = np.arange(len(w_keys))
    width = 0.19

    ax = axes[0]
    for i, a in enumerate(algos):
        means = [summary[w]["stats"][a]["mean_cmp_per_char"] for w in w_keys]
        stds = [summary[w]["stats"][a]["std_cmp_per_char"] for w in w_keys]
        bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=3, label=a, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + 0.035, f"{m:.2f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(w_labels, fontsize=9)
    ax.set_ylabel("Comparisons per Text Char (lower is better)", fontsize=9)
    ax.set_title("Exact String Matching Comparisons (m=12, 12 Seeds)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(summary[w]["stats"][a]["mean_cmp_per_char"] + summary[w]["stats"][a]["std_cmp_per_char"] for w in w_keys for a in algos) * 1.24)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8)

    ax2 = axes[1]
    red_bmh = [(1.0 - summary[w]["stats"]["Berry-Ravindran"]["mean_cmp_per_char"] / summary[w]["stats"]["BMH"]["mean_cmp_per_char"]) * 100 for w in w_keys]
    red_kmp = [(1.0 - summary[w]["stats"]["Berry-Ravindran"]["mean_cmp_per_char"] / summary[w]["stats"]["KMP"]["mean_cmp_per_char"]) * 100 for w in w_keys]
    w2 = 0.32
    b1 = ax2.bar(x - w2 / 2, red_bmh, w2, label="BR Reduction vs BMH (%)", color="#10b981", edgecolor="#0f172a", linewidth=0.6)
    b2 = ax2.bar(x + w2 / 2, red_kmp, w2, label="BR Reduction vs KMP (%)", color="#2563eb", edgecolor="#0f172a", linewidth=0.6)
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            ax2.text(b.get_x() + b.get_width() / 2, h + 1.5, f"{h:+.1f}%", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(w_labels, fontsize=9)
    ax2.set_ylabel("Comparison Reduction (%)", fontsize=9)
    ax2.set_title(f"BR Efficiency Gain ({VERDICT_EN[verdict]})", fontsize=10.0, fontweight="bold")
    ax2.set_ylim(0, 108)
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close()
    print(f"P12 DONE: verdict={verdict}, dna={dna_wins}, bin={bin_wins}, asc={asc_wins}")


if __name__ == "__main__":
    main()
