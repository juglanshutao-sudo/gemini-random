#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): Exact Single-Pattern String Matching —
Knuth-Morris-Pratt (KMP) vs Boyer-Moore-Horspool (BMH) vs Rabin-Karp vs Naive Search.

Preregistered Hypotheses:
- H1 (Large-Alphabet Sublinear Skipping, Σ=26 English-like text, N=40,000, M=16, 12 seeds):
  Boyer-Moore-Horspool (BMH) cuts character comparisons by >= 75% vs KMP and >= 70% vs Naive.
- H2 (Pathological Periodic Worst-Case, T='a'*12,000 + 'b', P='a'*31 + 'b', M=32):
  KMP stays strictly linear (<= 2.1 comparisons/char), whereas both BMH and Naive degrade to >= 15
  comparisons/char (making KMP >= 8× fewer comparisons than BMH on periodic inputs).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def naive_count(text: str, pat: str) -> tuple[int, int]:
    n, m = len(text), len(pat)
    cmps = 0
    hits = 0
    for i in range(n - m + 1):
        ok = True
        for j in range(m):
            cmps += 1
            if text[i + j] != pat[j]:
                ok = False
                break
        if ok:
            hits += 1
    return hits, cmps


def kmp_count(text: str, pat: str) -> tuple[int, int]:
    n, m = len(text), len(pat)
    lps = [0] * m
    k = 0
    cmps = 0
    for i in range(1, m):
        while k > 0:
            cmps += 1
            if pat[k] == pat[i]:
                break
            k = lps[k - 1]
        if k == 0:
            cmps += 1
            if pat[0] == pat[i]:
                k = 1
        else:
            k += 1
        lps[i] = k

    hits = 0
    j = 0
    for i in range(n):
        while j > 0:
            cmps += 1
            if text[i] == pat[j]:
                break
            j = lps[j - 1]
        if j == 0:
            cmps += 1
            if text[i] == pat[0]:
                j = 1
        else:
            j += 1
        if j == m:
            hits += 1
            j = lps[j - 1]
    return hits, cmps


def bmh_count(text: str, pat: str) -> tuple[int, int]:
    n, m = len(text), len(pat)
    shift: dict[str, int] = {}
    for i in range(m - 1):
        shift[pat[i]] = m - 1 - i
    cmps = 0
    hits = 0
    i = 0
    while i <= n - m:
        j = m - 1
        while j >= 0:
            cmps += 1
            if text[i + j] != pat[j]:
                break
            j -= 1
        if j < 0:
            hits += 1
        i += shift.get(text[i + m - 1], m)
    return hits, cmps


def rk_count(text: str, pat: str) -> tuple[int, int]:
    """Rolling polynomial hash (mod 2^61-1 proxy via 1_000_000_007); counts hash-step ops + char verifications."""
    n, m = len(text), len(pat)
    base, mod = 257, 1000000007
    hp = 0
    ht = 0
    pow_b = 1
    for i in range(m):
        hp = (hp * base + ord(pat[i])) % mod
        ht = (ht * base + ord(text[i])) % mod
        if i > 0:
            pow_b = (pow_b * base) % mod
    ops = n  # 1 rolling hash evaluation per position
    hits = 0
    for i in range(n - m + 1):
        if ht == hp:
            ok = True
            for j in range(m):
                ops += 1
                if text[i + j] != pat[j]:
                    ok = False
                    break
            if ok:
                hits += 1
        if i < n - m:
            ht = ((ht - ord(text[i]) * pow_b) * base + ord(text[i + m])) % mod
    return hits, ops


def run_experiment(n_seeds: int = 12) -> dict:
    algos = [("KMP", kmp_count), ("BMH", bmh_count), ("RabinKarp", rk_count), ("Naive", naive_count)]
    regimes = ["english_sigma26", "dna_sigma4", "periodic_worst", "diag_bmh_worst"]
    c_per_char = {r: {a: [] for a, _ in algos} for r in regimes}

    alpha26 = list("abcdefghijklmnopqrstuvwxyz")
    alpha4 = list("ACGT")

    for seed in range(n_seeds):
        rng = np.random.default_rng(161100 + seed)
        # 1. English-like Σ=26, N=40,000, M=16
        t26 = "".join(rng.choice(alpha26, size=40000).tolist())
        p26 = "".join(rng.choice(alpha26, size=16).tolist())
        # Inject 10 known hits
        t26_list = list(t26)
        for pos in range(2000, 38000, 3600):
            t26_list[pos : pos + 16] = list(p26)
        t26 = "".join(t26_list)

        # 2. DNA Σ=4, N=40,000, M=16
        t4 = "".join(rng.choice(alpha4, size=40000).tolist())
        p4 = "".join(rng.choice(alpha4, size=16).tolist())

        # 3. Pathological periodic: T='a'*12000 + 'b', P='a'*31 + 'b' (add tiny seed jitter in length)
        t_per = "a" * (12000 + seed * 7) + "b"
        p_per = "a" * 31 + "b"

        p_bmh_worst = "b" + "a" * 31
        for rname, txt, pat in [("english_sigma26", t26, p26), ("dna_sigma4", t4, p4), ("periodic_worst", t_per, p_per), ("diag_bmh_worst", t_per, p_bmh_worst)]:
            ref_hits = None
            for aname, fn in algos:
                hits, cmps = fn(txt, pat)
                if ref_hits is None:
                    ref_hits = hits
                else:
                    assert hits == ref_hits, f"Match count mismatch in {rname} for {aname}: {hits} != {ref_hits}"
                c_per_char[rname][aname].append(cmps / len(txt))

    summary: dict = {"config": {"n_seeds": n_seeds, "N_random": 40000, "M_random": 16, "M_periodic": 32}, "regimes": {}}
    for rname in regimes:
        summary["regimes"][rname] = {
            a: {
                "mean_ops_per_char": round(float(np.mean(c_per_char[rname][a])), 4),
                "std_ops_per_char": round(float(np.std(c_per_char[rname][a], ddof=1)), 4),
            }
            for a, _ in algos
        }

    e26 = summary["regimes"]["english_sigma26"]
    per = summary["regimes"]["periodic_worst"]
    summary["derived"] = {
        "h1_bmh_cut_vs_kmp_pct": round((1.0 - e26["BMH"]["mean_ops_per_char"] / e26["KMP"]["mean_ops_per_char"]) * 100.0, 2),
        "h1_bmh_cut_vs_naive_pct": round((1.0 - e26["BMH"]["mean_ops_per_char"] / e26["Naive"]["mean_ops_per_char"]) * 100.0, 2),
        "h2_kmp_periodic_ops_per_char": per["KMP"]["mean_ops_per_char"],
        "h2_bmh_periodic_ops_per_char": per["BMH"]["mean_ops_per_char"],
        "h2_kmp_speedup_vs_bmh_periodic_x": round(per["BMH"]["mean_ops_per_char"] / per["KMP"]["mean_ops_per_char"], 2),
        "diag_bmh_worst_bmh_ops_per_char": summary["regimes"]["diag_bmh_worst"]["BMH"]["mean_ops_per_char"],
        "diag_bmh_worst_kmp_ops_per_char": summary["regimes"]["diag_bmh_worst"]["KMP"]["mean_ops_per_char"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    algos = [
        ("BMH", "#16a34a", "Boyer-Moore-\nHorspool"),
        ("KMP", "#2563eb", "KMP"),
        ("RabinKarp", "#f59e0b", "Rabin-Karp"),
        ("Naive", "#dc2626", "Naive"),
    ]
    # Panel 1: Random Σ=26 & DNA Σ=4
    x = np.arange(len(algos))
    w = 0.35
    y26 = [summary["regimes"]["english_sigma26"][a]["mean_ops_per_char"] for a, _, _ in algos]
    y4 = [summary["regimes"]["dna_sigma4"][a]["mean_ops_per_char"] for a, _, _ in algos]
    b1 = ax1.bar(x - w / 2, y26, w, color="#2563eb", label="English-like (Σ=26)")
    b2 = ax1.bar(x + w / 2, y4, w, color="#16a34a", label="DNA (Σ=4)")
    mx1 = max(max(y26), max(y4))
    for bars, vals in [(b1, y26), (b2, y4)]:
        for b, v in zip(bars, vals):
            ax1.text(b.get_x() + b.get_width() / 2, v + mx1 * 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax1.set_ylim(0, mx1 * 1.25)
    ax1.set_xticks(x)
    ax1.set_xticklabels([l for _, _, l in algos])
    ax1.set_ylabel("Comparisons / Hash-Ops per Text Char")
    ax1.set_title("Random Text (M=16): Sublinear BMH Skipping", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=8.2)

    # Panel 2: Pathological Periodic Worst Case
    yp = [summary["regimes"]["periodic_worst"][a]["mean_ops_per_char"] for a, _, _ in algos]
    bp = ax2.bar([l for _, _, l in algos], yp, color=[c for _, c, _ in algos])
    mx2 = max(yp)
    for b, v in zip(bp, yp):
        ax2.text(b.get_x() + b.get_width() / 2, v + mx2 * 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax2.set_ylim(0, mx2 * 1.25)
    ax2.set_ylabel("Comparisons / Hash-Ops per Text Char")
    ax2.set_title("Pathological Periodic (T='a'*12k+'b', P='a'*31+'b')", fontsize=10.0, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Single-Pattern String Matching: KMP vs BMH vs Rabin-Karp vs Naive (12 Seeds)", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    txt = "ababcabcabababd"
    pat = "ababd"
    for fn in (naive_count, kmp_count, bmh_count, rk_count):
        hits, _ = fn(txt, pat)
        assert hits == 1, f"{fn.__name__} failed: {hits}"
    print("string_match_lab self-test: PASS (all 4 algorithms match identically)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
