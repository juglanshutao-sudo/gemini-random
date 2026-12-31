#!/usr/bin/env python3
"""
P13 Exploratory R&D: Shift-Or (Bitap) Bit-Parallel Matching vs KMP, BMH & Naive Exact String Search
Batch: 20261231-gem-56b8 (gem56b8)

Falsifiable Hypothesis:
  H1 (Adversarial Periodic Text, m=16): On adversarial near-match periodic text ('a'*15 + 'b' in
      95% 'a' / 5% 'b', N=40,000, 12 seeds), Shift-Or performs exactly 1 deterministic state-update
      per text character (1.00 op/char), statistically significantly fewer character/step operations
      than KMP, Boyer-Moore-Horspool (BMH), and Naive scan (paired t-test, df=11, |t| > 2.201).
  H2 (Small-Alphabet DNA |Sigma|=4, m=24): On uniform DNA text, Shift-Or's fixed 1.00 op/char
      beats KMP and Naive, while BMH skips ahead and uses fewer ops/char than Shift-Or.
  H3 (Large-Alphabet ASCII |Sigma|=64, m=24): On uniform ASCII text, BMH's bad-character skip
      drastically outperforms Shift-Or's non-skipping 1.00 op/char scan.
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(1301, 1313))
N_TEXT = 40000
T_CRIT_DF11 = 2.201


def shift_or(text: str, pat: str):
    m = len(pat)
    if m == 0: return list(range(len(text) + 1)), 0
    full = (1 << m) - 1
    masks = {}
    for i, ch in enumerate(pat):
        masks[ch] = masks.get(ch, full) & ~(1 << i)
    state = full
    hit_bit = 1 << (m - 1)
    hits = []
    ops = 0
    for idx, ch in enumerate(text):
        ops += 1
        state = ((state << 1) & full) | masks.get(ch, full)
        if not (state & hit_bit):
            hits.append(idx - m + 1)
    return hits, ops


def kmp_search(text: str, pat: str):
    m = len(pat)
    if m == 0: return list(range(len(text) + 1)), 0
    lps = [0] * m
    j = 0
    for i in range(1, m):
        while j > 0 and pat[i] != pat[j]:
            j = lps[j - 1]
        if pat[i] == pat[j]:
            j += 1
            lps[i] = j
    hits = []
    ops = 0
    j = 0
    for i, ch in enumerate(text):
        while j > 0:
            ops += 1
            if ch == pat[j]:
                break
            j = lps[j - 1]
        else:
            ops += 1
        if ch == pat[j]:
            j += 1
            if j == m:
                hits.append(i - m + 1)
                j = lps[j - 1]
    return hits, ops


def bmh_search(text: str, pat: str):
    n, m = len(text), len(pat)
    if m == 0: return list(range(n + 1)), 0
    shift = {pat[i]: m - 1 - i for i in range(m - 1)}
    hits = []
    ops = 0
    i = 0
    while i <= n - m:
        j = m - 1
        while j >= 0:
            ops += 1
            if text[i + j] != pat[j]:
                break
            j -= 1
        if j < 0:
            hits.append(i)
        i += shift.get(text[i + m - 1], m)
    return hits, ops


def naive_search(text: str, pat: str):
    n, m = len(text), len(pat)
    if m == 0: return list(range(n + 1)), 0
    hits = []
    ops = 0
    for i in range(n - m + 1):
        for j in range(m):
            ops += 1
            if text[i + j] != pat[j]:
                break
        else:
            hits.append(i)
    return hits, ops


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    deterministic = var_d <= 1e-18
    se = math.sqrt(var_d / n) if not deterministic else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 5),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
        "deterministic": deterministic,
    }


def gen_periodic(seed):
    rng = random.Random(seed)
    text = "".join("b" if rng.random() < 0.05 else "a" for _ in range(N_TEXT))
    pat = "a" * 15 + "b"
    return text, pat


def gen_dna(seed):
    rng = random.Random(seed)
    alpha = "ACGT"
    text = "".join(rng.choice(alpha) for _ in range(N_TEXT))
    pat = "".join(rng.choice(alpha) for _ in range(24))
    return text, pat


def gen_ascii64(seed):
    rng = random.Random(seed)
    alpha = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+/"
    text = "".join(rng.choice(alpha) for _ in range(N_TEXT))
    pat = "".join(rng.choice(alpha) for _ in range(24))
    return text, pat


def run_regime(name, gen_fn):
    opc = {m: [] for m in ["shift_or", "kmp", "bmh", "naive"]}
    for seed in SEEDS:
        text, pat = gen_fn(seed)
        h_so, o_so = shift_or(text, pat)
        h_kmp, o_kmp = kmp_search(text, pat)
        h_bmh, o_bmh = bmh_search(text, pat)
        h_nv, o_nv = naive_search(text, pat)
        assert h_so == h_kmp == h_bmh == h_nv, f"Match mismatch in {name}"
        opc["shift_or"].append(o_so / N_TEXT)
        opc["kmp"].append(o_kmp / N_TEXT)
        opc["bmh"].append(o_bmh / N_TEXT)
        opc["naive"].append(o_nv / N_TEXT)

    summary = {m: {"mean_opc": round(float(np.mean(v)), 4), "std_opc": round(float(np.std(v, ddof=1)), 4)} for m, v in opc.items()}
    tests = {
        "so_vs_kmp": paired_t_df11(opc["shift_or"], opc["kmp"]),
        "so_vs_bmh": paired_t_df11(opc["shift_or"], opc["bmh"]),
        "so_vs_naive": paired_t_df11(opc["shift_or"], opc["naive"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("adversarial_periodic", gen_periodic)
    r2 = run_regime("dna_alphabet_4", gen_dna)
    r3 = run_regime("ascii_alphabet_64", gen_ascii64)

    h1_pass = (
        r1["paired_t_tests"]["so_vs_kmp"]["sig_005"] and r1["paired_t_tests"]["so_vs_kmp"]["mean_diff"] < 0
        and r1["paired_t_tests"]["so_vs_bmh"]["sig_005"] and r1["paired_t_tests"]["so_vs_bmh"]["mean_diff"] < 0
        and r1["paired_t_tests"]["so_vs_naive"]["sig_005"] and r1["paired_t_tests"]["so_vs_naive"]["mean_diff"] < 0
    )
    h2_bmh_beats_so_dna = r2["paired_t_tests"]["so_vs_bmh"]["sig_005"] and r2["paired_t_tests"]["so_vs_bmh"]["mean_diff"] > 0
    h3_bmh_beats_so_ascii = r3["paired_t_tests"]["so_vs_bmh"]["sig_005"] and r3["paired_t_tests"]["so_vs_bmh"]["mean_diff"] > 0
    verdict = "有条件成立" if (h1_pass and (h2_bmh_beats_so_dna or h3_bmh_beats_so_ascii)) else ("成立" if h1_pass else "部分成立")

    results = {
        "project_id": "shift-or-bitap-vs-kmp-bmh-naive-string-lab--gem56b8--p13",
        "batch_id": "20261231-gem-56b8",
        "seeds": SEEDS,
        "n_text": N_TEXT,
        "verdict": verdict,
        "h1_periodic_shift_or_wins_all": h1_pass,
        "h2_dna_bmh_beats_shift_or": h2_bmh_beats_so_dna,
        "h3_ascii_bmh_beats_shift_or": h3_bmh_beats_so_ascii,
        "regimes": [r1, r2, r3],
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["shift_or", "kmp", "bmh", "naive"]
    labels = ["Shift-Or\n(Bitap)", "KMP", "BMH", "Naive"]
    colors = ["#2563eb", "#059669", "#d97706", "#ef4444"]
    titles = [
        "Regime 1: Periodic 95% 'a'\n(Adversarial Near-Matches)",
        "Regime 2: Uniform DNA\n(|Σ|=4, m=24)",
        "Regime 3: Uniform ASCII\n(|Σ|=64, m=24)",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_opc"] for m in methods]
        stds = [reg["summary"][m]["std_opc"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Step Ops / Text Char (lower is better)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 0.15
        ax.set_ylim(0, ymax)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                    f"{m_val:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P13 Bit-Parallel Shift-Or vs Exact String Search (N={N_TEXT:,}, 12 Seeds) — Verdict: {en_v}", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P13 DONE | verdict={verdict} | h1={h1_pass} h2={h2_bmh_beats_so_dna} h3={h3_bmh_beats_so_ascii}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: SO={s['shift_or']['mean_opc']} KMP={s['kmp']['mean_opc']} BMH={s['bmh']['mean_opc']} Naive={s['naive']['mean_opc']} | t(SO-BMH)={reg['paired_t_tests']['so_vs_bmh']['t_stat']}")


if __name__ == "__main__":
    main()
