#!/usr/bin/env python3
"""P15 Exploratory R&D: Two-Way (Crochemore-Perrin) vs Boyer-Moore-Horspool vs KMP vs Naive."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5701, 5713))
TEXT_LEN = 30000
PAT_LEN = 16
T_CRIT_DF11 = 2.201


def _max_suffix(pat: str, reverse_order: bool) -> Tuple[int, int]:
    """Compute maximal suffix and its period (Crochemore-Perrin 1991)."""
    m = len(pat)
    ms = -1
    j = 0
    k = 1
    p = 1
    while j + k < m:
        a = pat[j + k]
        b = pat[ms + k]
        less = (a > b) if reverse_order else (a < b)
        greater = (a < b) if reverse_order else (a > b)
        if less:
            j += k
            k = 1
            p = j - ms
        elif a == b:
            if k != p:
                k += 1
            else:
                j += p
                k = 1
        else:
            ms = j
            j = ms + 1
            k = 1
            p = 1
    return ms, p


def two_way_search(text: str, pat: str) -> Tuple[List[int], int]:
    """Crochemore-Perrin Two-Way string matching, counting text-pattern char comparisons."""
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    i1, p1 = _max_suffix(pat, False)
    i2, p2 = _max_suffix(pat, True)
    if i1 > i2:
        ell, per = i1, p1
    else:
        ell, per = i2, p2
    matches: List[int] = []
    comps = 0
    # Check if u = pat[:ell+1] is a suffix of v[:per]
    if pat[:ell + 1] == pat[per:per + ell + 1]:
        j = 0
        memory = -1
        while j <= n - m:
            i = max(ell, memory) + 1
            while i < m:
                comps += 1
                if pat[i] == text[i + j]:
                    i += 1
                else:
                    break
            if i >= m:
                i = ell
                while i > memory:
                    comps += 1
                    if pat[i] == text[i + j]:
                        i -= 1
                    else:
                        break
                if i <= memory:
                    matches.append(j)
                j += per
                memory = m - per - 1
            else:
                j += i - ell
                memory = -1
    else:
        per = max(ell + 1, m - ell - 1) + 1
        j = 0
        while j <= n - m:
            i = ell + 1
            while i < m:
                comps += 1
                if pat[i] == text[i + j]:
                    i += 1
                else:
                    break
            if i >= m:
                i = ell
                while i >= 0:
                    comps += 1
                    if pat[i] == text[i + j]:
                        i -= 1
                    else:
                        break
                if i < 0:
                    matches.append(j)
                j += per
            else:
                j += i - ell
    return matches, comps


def bmh_search(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    skip = {pat[i]: m - 1 - i for i in range(m - 1)}
    matches: List[int] = []
    comps = 0
    j = 0
    while j <= n - m:
        i = m - 1
        while i >= 0:
            comps += 1
            if text[j + i] == pat[i]:
                i -= 1
            else:
                break
        if i < 0:
            matches.append(j)
        j += skip.get(text[j + m - 1], m)
    return matches, comps


def kmp_search(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    lps = [0] * m
    k = 0
    for i in range(1, m):
        while k > 0 and pat[k] != pat[i]:
            k = lps[k - 1]
        if pat[k] == pat[i]:
            k += 1
        lps[i] = k
    matches: List[int] = []
    comps = 0
    q = 0
    for i in range(n):
        while q > 0:
            comps += 1
            if pat[q] == text[i]:
                q += 1
                break
            q = lps[q - 1]
        else:
            comps += 1
            if pat[0] == text[i]:
                q = 1
        if q == m:
            matches.append(i - m + 1)
            q = lps[q - 1]
    return matches, comps


def naive_search(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    matches: List[int] = []
    comps = 0
    for j in range(n - m + 1):
        ok = True
        for i in range(m):
            comps += 1
            if text[j + i] != pat[i]:
                ok = False
                break
        if ok:
            matches.append(j)
    return matches, comps


def gen_case(regime: str, seed: int) -> Tuple[str, str]:
    rng = random.Random(seed)
    if regime == "ASCII-26":
        alph = "abcdefghijklmnopqrstuvwxyz"
        txt = "".join(rng.choices(alph, k=TEXT_LEN))
        pat = "".join(rng.choices(alph, k=PAT_LEN))
        # Inject 20 exact occurrences
        chars = list(txt)
        for pos in rng.sample(range(0, TEXT_LEN - PAT_LEN, PAT_LEN + 5), 20):
            chars[pos:pos + PAT_LEN] = list(pat)
        return "".join(chars), pat
    if regime == "DNA-4":
        alph = "ACGT"
        txt = "".join(rng.choices(alph, k=TEXT_LEN))
        pat = "".join(rng.choices(alph, k=PAT_LEN))
        chars = list(txt)
        for pos in rng.sample(range(0, TEXT_LEN - PAT_LEN, PAT_LEN + 5), 20):
            chars[pos:pos + PAT_LEN] = list(pat)
        return "".join(chars), pat
    if regime == "Periodic-Binary":
        # Classic worst-case for BMH & Naive: text mostly 'a' with sparse 'b', pat = 'b' + 'a'*(PAT_LEN-1)
        chars = ["a"] * TEXT_LEN
        for idx in range(0, TEXT_LEN, rng.randint(180, 260)):
            chars[idx] = "b"
        pat = "b" + "a" * (PAT_LEN - 1)
        return "".join(chars), pat
    raise ValueError(regime)


def paired_t(a: List[float], b: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 2),
        "std_diff": round(math.sqrt(max(0.0, var_d)), 2),
        "t_stat": round(t_stat, 3),
        "significant": abs(t_stat) > T_CRIT_DF11,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["ASCII-26", "DNA-4", "Periodic-Binary"]
    algos = ["Two-Way", "BMH", "KMP", "Naive"]
    runners = {"Two-Way": two_way_search, "BMH": bmh_search, "KMP": kmp_search, "Naive": naive_search}
    res: Dict[str, Dict[str, List[float]]] = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for seed in SEEDS:
            text, pat = gen_case(r, seed)
            ref = [i for i in range(len(text) - len(pat) + 1) if text[i:i + len(pat)] == pat]
            for a in algos:
                ms, comps = runners[a](text, pat)
                assert ms == ref, f"{a} mismatch on {r} seed={seed}: {len(ms)} vs {len(ref)}"
                res[r][a].append(float(comps))

    summary = {}
    for r in regimes:
        summary[r] = {
            "mean_comparisons": {a: round(sum(res[r][a]) / len(SEEDS), 1) for a in algos},
            "std_comparisons": {
                a: round(math.sqrt(sum((v - sum(res[r][a]) / len(SEEDS)) ** 2 for v in res[r][a]) / (len(SEEDS) - 1)), 1)
                for a in algos
            },
            "tests": {
                "BMH_vs_TwoWay": paired_t(res[r]["BMH"], res[r]["Two-Way"]),
                "TwoWay_vs_KMP": paired_t(res[r]["Two-Way"], res[r]["KMP"]),
                "TwoWay_vs_BMH": paired_t(res[r]["Two-Way"], res[r]["BMH"]),
            },
        }

    h_ascii_bmh = summary["ASCII-26"]["tests"]["BMH_vs_TwoWay"]["mean_diff"] < 0 and summary["ASCII-26"]["tests"]["BMH_vs_TwoWay"]["significant"]
    h_periodic_tw_beats_bmh = summary["Periodic-Binary"]["tests"]["TwoWay_vs_BMH"]["mean_diff"] < 0 and summary["Periodic-Binary"]["tests"]["TwoWay_vs_BMH"]["significant"]
    h_tw_linear_bound = all(max(res[r]["Two-Way"]) <= 2.0 * TEXT_LEN for r in regimes)

    verdict = "成立" if (h_ascii_bmh and h_periodic_tw_beats_bmh and h_tw_linear_bound) else "有条件成立"
    payload = {
        "seeds": SEEDS,
        "text_len": TEXT_LEN,
        "pat_len": PAT_LEN,
        "t_crit_df11_alpha005": T_CRIT_DF11,
        "checks": {
            "ascii_bmh_beats_twoway": h_ascii_bmh,
            "periodic_twoway_beats_bmh": h_periodic_tw_beats_bmh,
            "twoway_within_2n_bound_all_regimes": h_tw_linear_bound,
        },
        "verdict": verdict,
        "summary": summary,
    }
    (out_dir / "benchmark_results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=140)
    x = list(range(len(regimes)))
    w = 0.19
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    for i, a in enumerate(algos):
        means = [summary[r]["mean_comparisons"][a] for r in regimes]
        stds = [summary[r]["std_comparisons"][a] for r in regimes]
        offs = [xi + (i - 1.5) * w for xi in x]
        bars = ax.bar(offs, means, width=w, yerr=stds, capsize=3, label=a, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, (m + sd) * 1.09, f"{int(round(m)):,}", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(regimes, fontsize=10)
    ax.set_ylabel("Character Comparisons (Log Scale, Lower is Better)", fontsize=10)
    ax.set_title("String Matching: Two-Way (Crochemore-Perrin) vs BMH vs KMP vs Naive (T=30,000, m=16, 12 Seeds)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(1000, max(summary[r]["mean_comparisons"][a] for r in regimes for a in algos) * 2.8)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.legend(frameon=True, loc="upper left")
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png")
    plt.close()
    print(f"P15 DONE | verdict={verdict} | checks={payload['checks']}")
    for r in regimes:
        print(f"  {r}: {summary[r]['mean_comparisons']}")


if __name__ == "__main__":
    main()
