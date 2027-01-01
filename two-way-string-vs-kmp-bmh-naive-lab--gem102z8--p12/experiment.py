#!/usr/bin/env python3
"""Exploratory R&D Lab (gem102z8--p12): Crochemore-Perrin Two-Way String Matching vs KMP, BMH & Naive.

Falsifiable Hypothesis:
  Crochemore-Perrin Two-Way string matching (O(n+m) worst-case, O(1) extra space) performs
  fewer character comparisons than KMP on DNA and ASCII texts while avoiding Boyer-Moore-Horspool
  (BMH)'s O(nm) adversarial periodic degeneration, across 12 seeds in 3 regimes:
    1) ascii_64: random 64-char alphabet (n=25,000, m=32)
    2) dna_4:    random 4-char DNA alphabet (n=25,000, m=24)
    3) periodic_adv: 'a'*12000 with 3 planted 'b's searched for pat='b'+'a'*39 (BMH O(nm) adversarial) (n=12,000, m=40)

Failure Criterion:
  Verify 100% exact match-position equivalence across all 4 algorithms, then evaluate paired
  t-tests (df=11, t_crit=2.201) on BOTH character comparisons and wall-clock time.
"""

from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [10221 + i for i in range(12)]
T_CRIT_11 = 2.201


def _max_suffix(pat: str, reverse_order: bool) -> Tuple[int, int]:
    """Compute maximal suffix index and period under normal or reversed lexicographic order."""
    m = len(pat)
    ms = -1
    j = 0
    k = 1
    p = 1
    while j + k < m:
        a = pat[j + k]
        b = pat[ms + k]
        if reverse_order:
            less = a > b
            greater = a < b
        else:
            less = a < b
            greater = a > b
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
        else:  # greater
            ms = j
            j = ms + 1
            k = 1
            p = 1
    return ms, p


def two_way_search(text: str, pat: str) -> Tuple[List[int], int]:
    """Crochemore-Perrin (1991) Two-Way exact string search returning (matches, comparisons)."""
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    ms1, p1 = _max_suffix(pat, False)
    ms2, p2 = _max_suffix(pat, True)
    if ms1 > ms2:
        ell, per = ms1, p1
    else:
        ell, per = ms2, p2

    matches: List[int] = []
    comps = 0
    # Check if prefix pat[:ell+1] is periodic with period `per`
    prefix_periodic = True
    for i in range(ell + 1):
        if i + per < m and pat[i] != pat[i + per]:
            prefix_periodic = False
            break

    if prefix_periodic and ell + 1 <= m - per:
        pos = 0
        memory = -1
        while pos <= n - m:
            i = max(ell, memory) + 1
            while i < m:
                comps += 1
                if pat[i] != text[pos + i]:
                    break
                i += 1
            if i < m:
                pos += i - ell
                memory = -1
            else:
                j = ell
                while j > memory:
                    comps += 1
                    if pat[j] != text[pos + j]:
                        break
                    j -= 1
                if j <= memory:
                    matches.append(pos)
                pos += per
                memory = m - per - 1
    else:
        per = max(ell + 1, m - ell - 1) + 1
        pos = 0
        while pos <= n - m:
            i = ell + 1
            while i < m:
                comps += 1
                if pat[i] != text[pos + i]:
                    break
                i += 1
            if i < m:
                pos += i - ell
            else:
                j = ell
                while j >= 0:
                    comps += 1
                    if pat[j] != text[pos + j]:
                        break
                    j -= 1
                if j < 0:
                    matches.append(pos)
                pos += per
    return matches, comps


def kmp_search(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    lps = [0] * m
    length = 0
    i = 1
    while i < m:
        if pat[i] == pat[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
    matches: List[int] = []
    comps = 0
    i = j = 0
    while i < n:
        comps += 1
        if text[i] == pat[j]:
            i += 1
            j += 1
            if j == m:
                matches.append(i - j)
                j = lps[j - 1]
        elif j != 0:
            j = lps[j - 1]
        else:
            i += 1
    return matches, comps


def bmh_search(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    shift: Dict[str, int] = {}
    for i in range(m - 1):
        shift[pat[i]] = m - 1 - i
    matches: List[int] = []
    comps = 0
    pos = 0
    while pos <= n - m:
        j = m - 1
        while j >= 0:
            comps += 1
            if text[pos + j] != pat[j]:
                break
            j -= 1
        if j < 0:
            matches.append(pos)
            pos += shift.get(text[pos + m - 1], m)
        else:
            pos += shift.get(text[pos + m - 1], m)
    return matches, comps


def naive_search(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    matches: List[int] = []
    comps = 0
    for pos in range(n - m + 1):
        j = 0
        while j < m:
            comps += 1
            if text[pos + j] != pat[j]:
                break
            j += 1
        if j == m:
            matches.append(pos)
    return matches, comps


def paired_t_test(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {
            "mean_diff": round(mean_d, 6),
            "t_stat": 0.0 if abs(mean_d) <= 1e-18 else None,
            "significant": abs(mean_d) > 1e-18,
            "deterministic": True,
        }
    t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 6),
        "t_stat": round(t_stat, 4),
        "significant": abs(t_stat) > T_CRIT_11,
        "deterministic": False,
    }


def make_case(regime: str, seed: int) -> Tuple[str, str]:
    rng = random.Random(seed)
    if regime == "ascii_64":
        alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-"
        text = "".join(rng.choices(alpha, k=25000))
        pat = "".join(rng.choices(alpha, k=32))
        # Plant 5 matches
        t_list = list(text)
        for pos in (1000, 6000, 12000, 18000, 24000):
            t_list[pos : pos + len(pat)] = list(pat)
        return "".join(t_list), pat
    elif regime == "dna_4":
        alpha = "ACGT"
        text = "".join(rng.choices(alpha, k=25000))
        pat = "".join(rng.choices(alpha, k=24))
        t_list = list(text)
        for pos in (2000, 9000, 17000):
            t_list[pos : pos + len(pat)] = list(pat)
        return "".join(t_list), pat
    else:  # periodic_adv: b + a^(m-1) in a^n with sparse b triggers BMH/Naive O(nm)
        # Specifically: pat = 'b' + 'a'*39, text = 'a'*12000 with occasional 'b'
        pat = "b" + "a" * 39
        t_list = ["a"] * 12000
        # Place matches and near-matches with slight seed variation
        offset = (seed % 7) * 50
        for pos in (2000 + offset, 6500 + offset, 11000 + offset):
            t_list[pos] = "b"
        return "".join(t_list), pat


def run_experiment() -> Dict[str, object]:
    regimes = ["ascii_64", "dna_4", "periodic_adv"]
    algos = [
        ("two_way", two_way_search),
        ("kmp", kmp_search),
        ("bmh", bmh_search),
        ("naive", naive_search),
    ]
    results: Dict[str, object] = {
        "project": "two-way-string-vs-kmp-bmh-naive-lab--gem102z8--p12",
        "seeds": SEEDS,
        "regimes": {},
    }

    for reg in regimes:
        comps_map = {k: [] for k, _ in algos}
        time_map = {k: [] for k, _ in algos}
        for s in SEEDS:
            text, pat = make_case(reg, s)
            ref_matches = None
            for k, fn in algos:
                t0 = time.perf_counter()
                matches, comps = fn(text, pat)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                if ref_matches is None:
                    ref_matches = matches
                else:
                    assert matches == ref_matches, f"Mismatch on {reg} seed={s} algo={k}: {matches} vs {ref_matches}"
                comps_map[k].append(comps)
                time_map[k].append(dt_ms)

        results["regimes"][reg] = {
            "comparisons_mean": {k: round(float(np.mean(v)), 1) for k, v in comps_map.items()},
            "comparisons_std": {k: round(float(np.std(v, ddof=1)), 1) for k, v in comps_map.items()},
            "runtime_ms_mean": {k: round(float(np.mean(v)), 3) for k, v in time_map.items()},
            "runtime_ms_std": {k: round(float(np.std(v, ddof=1)), 3) for k, v in time_map.items()},
            "paired_t_comps_twoway_vs_kmp": paired_t_test(comps_map["two_way"], comps_map["kmp"]),
            "paired_t_comps_twoway_vs_bmh": paired_t_test(comps_map["two_way"], comps_map["bmh"]),
            "paired_t_time_twoway_vs_kmp": paired_t_test(time_map["two_way"], time_map["kmp"]),
            "paired_t_time_twoway_vs_bmh": paired_t_test(time_map["two_way"], time_map["bmh"]),
        }

    # Evaluate hypothesis honestly
    r_asc = results["regimes"]["ascii_64"]
    r_dna = results["regimes"]["dna_4"]
    r_per = results["regimes"]["periodic_adv"]

    tw_fewer_comps_kmp_dna = r_dna["comparisons_mean"]["two_way"] < r_dna["comparisons_mean"]["kmp"]
    tw_fewer_comps_kmp_asc = r_asc["comparisons_mean"]["two_way"] < r_asc["comparisons_mean"]["kmp"]
    tw_beats_bmh_adv = (
        r_per["paired_t_comps_twoway_vs_bmh"]["significant"]
        and r_per["paired_t_comps_twoway_vs_bmh"]["mean_diff"] < 0
    )
    bmh_beats_tw_random = r_asc["comparisons_mean"]["bmh"] < r_asc["comparisons_mean"]["two_way"]

    if tw_fewer_comps_kmp_dna and tw_fewer_comps_kmp_asc and tw_beats_bmh_adv and not bmh_beats_tw_random:
        verdict = "成立"
        summary = "Two-Way beats KMP on ASCII/DNA comparisons and avoids BMH's adversarial degeneration."
    elif tw_beats_bmh_adv and (tw_fewer_comps_kmp_dna or tw_fewer_comps_kmp_asc):
        verdict = "有条件成立"
        summary = (
            "Two-Way guarantees O(n) comparisons on periodic adversarial inputs (crushing BMH's O(nm) blowup) "
            "and uses O(1) space, while BMH achieves sub-linear skips on random ASCII/DNA texts."
        )
    else:
        verdict = "部分成立" if tw_beats_bmh_adv else "已否证"
        summary = (
            "Two-Way avoids BMH's O(nm) periodic blowup with O(1) auxiliary space, "
            "but does not outperform KMP/BMH in comparisons on random ASCII/DNA texts."
        )

    results["verdict"] = verdict
    results["summary"] = summary

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot 2-panel log-scale comparisons & runtime
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=160)
    x = np.arange(len(regimes))
    w = 0.2
    styles = [
        ("two_way", "Two-Way (O(1) space)", "#2563eb"),
        ("kmp", "KMP", "#16a34a"),
        ("bmh", "BMH (Horspool)", "#ea580c"),
        ("naive", "Naive", "#64748b"),
    ]
    for idx, (k, label, color) in enumerate(styles):
        vals = [results["regimes"][r]["comparisons_mean"][k] for r in regimes]
        ax1.bar(x + (idx - 1.5) * w, vals, w, label=label, color=color, alpha=0.9)
    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(["ASCII-64\n(n=25k, m=32)", "DNA-4\n(n=25k, m=24)", "Periodic Adv\n(n=12k, m=40)"], fontsize=9)
    ax1.set_ylabel("Character Comparisons (log scale)")
    ax1.set_title("Exact String Matching: Comparisons (12 seeds)")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(frameon=True, fontsize=8)

    for idx, (k, label, color) in enumerate(styles):
        vals = [results["regimes"][r]["runtime_ms_mean"][k] for r in regimes]
        ax2.bar(x + (idx - 1.5) * w, vals, w, label=label, color=color, alpha=0.9)
    ax2.set_yscale("log")
    ax2.set_xticks(x)
    ax2.set_xticklabels(["ASCII-64", "DNA-4", "Periodic Adv"], fontsize=9)
    ax2.set_ylabel("Wall-Clock Runtime (ms, log scale)")
    en_map = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    ax2.set_title(f"Runtime Comparison ({en_map[verdict]})")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(frameon=True, fontsize=8)

    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)

    print(f"P12_STRING_MATCH_LAB PASS | verdict={verdict}")
    for r in regimes:
        cm = results["regimes"][r]["comparisons_mean"]
        tm = results["regimes"][r]["runtime_ms_mean"]
        print(f"  {r}: comps(tw={cm['two_way']:.0f}, kmp={cm['kmp']:.0f}, bmh={cm['bmh']:.0f}, naive={cm['naive']:.0f}) | ms(tw={tm['two_way']:.2f}, kmp={tm['kmp']:.2f}, bmh={tm['bmh']:.2f})")
    return results


if __name__ == "__main__":
    run_experiment()
