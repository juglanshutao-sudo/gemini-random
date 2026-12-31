#!/usr/bin/env python3
"""
P13 Exploratory R&D: Sunday Quick-Search vs BMH, KMP & Rabin-Karp Exact String Matching
Batch: 20261231-gem-54z6 (gem54z6)

Falsifiable Hypothesis:
  H1 (Large Alphabet ASCII |Sigma|=64): Sunday Quick-Search (1990) performs statistically
      significantly fewer character comparisons than Boyer-Moore-Horspool (BMH), KMP, and
      Rabin-Karp (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201), while returning
      100% identical match positions to Python str.find.
  H2 (Small Alphabet DNA |Sigma|=4): Sunday retains a smaller but measurable comparison
      advantage over BMH and KMP on uniform 4-letter DNA streams.
  H3 (Adversarial Periodic Binary): On 99%-'a' / 1%-'b' periodic binary text with pattern
      'a'*(m-1)+'b', Sunday's left-to-right scan degrades to O(n*m) comparisons while KMP stays O(n)
      (and BMH's right-to-left scan mismatches 'b' immediately).
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(301, 313))  # 12 reproducible seeds
TEXT_LEN = 20000
PAT_LEN = 16
T_CRIT_DF11 = 2.201


def ref_find_all(text: str, pat: str):
    res = []
    start = 0
    while True:
        idx = text.find(pat, start)
        if idx == -1:
            break
        res.append(idx)
        start = idx + 1
    return res


def sunday_search(text: str, pat: str):
    n, m = len(text), len(pat)
    shift = {}
    for j, c in enumerate(pat):
        shift[c] = m - j
    matches = []
    comps = 0
    i = 0
    while i <= n - m:
        j = 0
        while j < m:
            comps += 1
            if text[i + j] != pat[j]:
                break
            j += 1
        if j == m:
            matches.append(i)
        if i + m >= n:
            break
        i += shift.get(text[i + m], m + 1)
    return matches, comps


def bmh_search(text: str, pat: str):
    n, m = len(text), len(pat)
    shift = {}
    for j in range(m - 1):
        shift[pat[j]] = m - 1 - j
    matches = []
    comps = 0
    i = 0
    while i <= n - m:
        j = m - 1
        while j >= 0:
            comps += 1
            if text[i + j] != pat[j]:
                break
            j -= 1
        if j < 0:
            matches.append(i)
        i += shift.get(text[i + m - 1], m)
    return matches, comps


def kmp_search(text: str, pat: str):
    n, m = len(text), len(pat)
    lps = [0] * m
    length = 0
    i = 1
    comps = 0
    while i < m:
        comps += 1
        if pat[i] == pat[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
    matches = []
    ti = pj = 0
    while ti < n:
        comps += 1
        if text[ti] == pat[pj]:
            ti += 1
            pj += 1
            if pj == m:
                matches.append(ti - pj)
                pj = lps[pj - 1]
        elif pj != 0:
            pj = lps[pj - 1]
        else:
            ti += 1
    return matches, comps


def rabin_karp_search(text: str, pat: str):
    """Rolling polynomial hash; counts 1 op per window hash check + exact char comps on hash hit."""
    n, m = len(text), len(pat)
    base = 256
    mod = 1000000007
    h_pow = pow(base, m - 1, mod)
    p_hash = 0
    t_hash = 0
    for i in range(m):
        p_hash = (p_hash * base + ord(pat[i])) % mod
        t_hash = (t_hash * base + ord(text[i])) % mod
    matches = []
    ops = 0
    for i in range(n - m + 1):
        ops += 1  # hash comparison
        if p_hash == t_hash:
            j = 0
            while j < m:
                ops += 1
                if text[i + j] != pat[j]:
                    break
                j += 1
            if j == m:
                matches.append(i)
        if i < n - m:
            t_hash = ((t_hash - ord(text[i]) * h_pow) * base + ord(text[i + m])) % mod
    return matches, ops


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    se = math.sqrt(var_d / n) if var_d > 0 else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if mean_d == 0 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 2),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
    }


def run_regime(name, gen_fn):
    comps = {m: [] for m in ["sunday", "bmh", "kmp", "rabin_karp"]}
    for seed in SEEDS:
        text, pat = gen_fn(seed)
        expected = ref_find_all(text, pat)
        for key, fn in [
            ("sunday", sunday_search),
            ("bmh", bmh_search),
            ("kmp", kmp_search),
            ("rabin_karp", rabin_karp_search),
        ]:
            got, cnt = fn(text, pat)
            assert got == expected, f"Mismatch in {name}/{key} seed={seed}: {got[:5]} vs {expected[:5]}"
            comps[key].append(cnt)

    summary = {
        m: {
            "mean_ops": round(float(np.mean(v)), 1),
            "std_ops": round(float(np.std(v, ddof=1)), 1),
            "ops_per_char": round(float(np.mean(v)) / TEXT_LEN, 4),
        }
        for m, v in comps.items()
    }
    tests = {
        "sunday_vs_bmh": paired_t_df11(comps["sunday"], comps["bmh"]),
        "sunday_vs_kmp": paired_t_df11(comps["sunday"], comps["kmp"]),
        "sunday_vs_rk": paired_t_df11(comps["sunday"], comps["rabin_karp"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def gen_ascii64(seed):
    rng = random.Random(seed)
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
    text = "".join(rng.choice(alphabet) for _ in range(TEXT_LEN))
    pat = "".join(rng.choice(alphabet) for _ in range(PAT_LEN))
    # Inject 5 deterministic occurrences
    t_list = list(text)
    for k in range(5):
        pos = rng.randrange(0, TEXT_LEN - PAT_LEN)
        t_list[pos:pos + PAT_LEN] = list(pat)
    return "".join(t_list), pat


def gen_dna4(seed):
    rng = random.Random(seed)
    alphabet = "ACGT"
    text = "".join(rng.choice(alphabet) for _ in range(TEXT_LEN))
    pat = "".join(rng.choice(alphabet) for _ in range(PAT_LEN))
    return text, pat


def gen_adversarial_periodic(seed):
    rng = random.Random(seed)
    # Mostly 'a' with ~1% 'b' perturbations; pattern is 'a'*(m-1)+'b'
    t_list = ["a" if rng.random() > 0.01 else "b" for _ in range(TEXT_LEN)]
    pat = "a" * (PAT_LEN - 1) + "b"
    return "".join(t_list), pat


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("ascii_alphabet_64", gen_ascii64)
    r2 = run_regime("dna_alphabet_4", gen_dna4)
    r3 = run_regime("adversarial_periodic_binary", gen_adversarial_periodic)

    h1_pass = (
        r1["paired_t_tests"]["sunday_vs_bmh"]["sig_005"]
        and r1["paired_t_tests"]["sunday_vs_bmh"]["mean_diff"] < 0
        and r1["paired_t_tests"]["sunday_vs_kmp"]["sig_005"]
        and r1["paired_t_tests"]["sunday_vs_kmp"]["mean_diff"] < 0
    )
    h3_invert = (
        r3["paired_t_tests"]["sunday_vs_kmp"]["sig_005"]
        and r3["paired_t_tests"]["sunday_vs_kmp"]["mean_diff"] > 0
    )
    verdict = "有条件成立" if (h1_pass and h3_invert) else ("成立" if h1_pass else "部分成立")

    results = {
        "project_id": "sunday-search-vs-kmp-bmh-rabinkarp-string-lab--gem54z6--p13",
        "batch_id": "20261231-gem-54z6",
        "seeds": SEEDS,
        "text_len": TEXT_LEN,
        "pat_len": PAT_LEN,
        "verdict": verdict,
        "h1_ascii_pass": h1_pass,
        "h3_adversarial_inversion": h3_invert,
        "regimes": [r1, r2, r3],
    }

    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["sunday", "bmh", "kmp", "rabin_karp"]
    labels = ["Sunday", "BMH", "KMP", "Rabin-Karp"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    titles = [
        "Regime 1: ASCII (|Σ|=64)",
        "Regime 2: DNA (|Σ|=4)",
        "Regime 3: Adversarial Periodic",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        vals = [reg["summary"][m]["ops_per_char"] for m in methods]
        errs = [reg["summary"][m]["std_ops"] / TEXT_LEN for m in methods]
        bars = ax.bar(labels, vals, yerr=errs, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Comparisons / Text Char", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(v + e for v, e in zip(vals, errs)) * 1.22 + 0.05
        ax.set_ylim(0, ymax)
        for bar, v, e in zip(bars, vals, errs):
            ax.text(bar.get_x() + bar.get_width() / 2, v + e + ymax * 0.025,
                    f"{v:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P13 Exact String Matching (n={TEXT_LEN:,}, m={PAT_LEN}, 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P13 DONE | verdict={verdict} | h1={h1_pass} | h3_invert={h3_invert}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        t_bmh = reg["paired_t_tests"]["sunday_vs_bmh"]
        t_kmp = reg["paired_t_tests"]["sunday_vs_kmp"]
        print(f"  {reg['regime']}: Sun={s['sunday']['mean_ops']} BMH={s['bmh']['mean_ops']} "
              f"KMP={s['kmp']['mean_ops']} RK={s['rabin_karp']['mean_ops']} | "
              f"t(Sun-BMH)={t_bmh['t_stat']} t(Sun-KMP)={t_kmp['t_stat']}")


if __name__ == "__main__":
    main()
