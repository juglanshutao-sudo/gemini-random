#!/usr/bin/env python3
"""Exploratory R&D Lab P15: Levenshtein vs Damerau-Levenshtein vs Jaro-Winkler vs Bigram Jaccard."""
import argparse
import json
import os
import random
import statistics
import time
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def levenshtein_sim(a: str, b: str) -> float:
    m, n = len(a), len(b)
    if m == 0 and n == 0:
        return 1.0
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        cur = [i] + [0] * n
        ai = a[i - 1]
        for j in range(1, n + 1):
            cost = 0 if ai == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return 1.0 - prev[n] / max(m, n)


def damerau_osa_sim(a: str, b: str) -> float:
    m, n = len(a), len(b)
    if m == 0 and n == 0:
        return 1.0
    d = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        d[i][0] = i
    for j in range(n + 1):
        d[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, d[i - 2][j - 2] + 1)
            d[i][j] = best
    return 1.0 - d[m][n] / max(m, n)


def jaro_winkler_sim(a: str, b: str, p: float = 0.1) -> float:
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if la == 0 or lb == 0:
        return 0.0
    win = max(0, max(la, lb) // 2 - 1)
    ma = [False] * la
    mb = [False] * lb
    matches = 0
    for i in range(la):
        lo = max(0, i - win)
        hi = min(lb, i + win + 1)
        for j in range(lo, hi):
            if not mb[j] and a[i] == b[j]:
                ma[i] = True
                mb[j] = True
                matches += 1
                break
    if matches == 0:
        return 0.0
    k = 0
    trans = 0
    for i in range(la):
        if ma[i]:
            while not mb[k]:
                k += 1
            if a[i] != b[k]:
                trans += 1
            k += 1
    jaro = (matches / la + matches / lb + (matches - trans / 2.0) / matches) / 3.0
    prefix = 0
    for i in range(min(4, la, lb)):
        if a[i] == b[i]:
            prefix += 1
        else:
            break
    return jaro + prefix * p * (1.0 - jaro)


def bigram_jaccard_sim(a: str, b: str) -> float:
    if a == b:
        return 1.0
    sa = {a[i:i+2] for i in range(len(a) - 1)} if len(a) >= 2 else {a}
    sb = {b[i:i+2] for i in range(len(b) - 1)} if len(b) >= 2 else {b}
    inter = len(sa & sb)
    union = len(sa | sb)
    return inter / union if union else 1.0


def build_corpus(rng: random.Random, size: int = 80) -> List[str]:
    firsts = ["alex", "elena", "marcus", "sophia", "daniel", "claire", "victor", "hannah", "lucas", "nadia",
              "martin", "rachel", "oliver", "tessa", "simon", "julia", "arthur", "megan", "felix", "iris"]
    lasts = ["anderson", "bergman", "carter", "dawson", "edwards", "fletcher", "graham", "henderson", "ingram", "jensen",
             "keller", "lawson", "mitchell", "nelson", "palmer", "quinn", "roberts", "sanders", "turner", "walker"]
    # Build close confusable pairs to make matching non-trivial
    names = set()
    while len(names) < size:
        f = rng.choice(firsts)
        l = rng.choice(lasts)
        names.add(f"{f} {l}")
    return sorted(names)


def corrupt_transposition(s: str, rng: random.Random) -> str:
    arr = list(s)
    # 2 adjacent transpositions (away from space)
    for _ in range(2):
        idx = rng.randint(1, len(arr) - 3)
        if arr[idx] != " " and arr[idx + 1] != " ":
            arr[idx], arr[idx + 1] = arr[idx + 1], arr[idx]
    return "".join(arr)


def corrupt_suffix_typo(s: str, rng: random.Random) -> str:
    arr = list(s)
    # Preserve prefix (first 4 chars), apply 2-3 edits in tail
    for _ in range(3):
        idx = rng.randint(4, len(arr) - 1)
        if arr[idx] != " ":
            arr[idx] = rng.choice("abcdefghijklmnopqrstuvwxyz")
    return "".join(arr)


def corrupt_token_swap(s: str, rng: random.Random) -> str:
    parts = s.split(" ")
    swapped = f"{parts[1]} {parts[0]}"
    arr = list(swapped)
    idx = rng.randint(0, len(arr) - 1)
    if arr[idx] != " ":
        arr[idx] = rng.choice("abcdefghijklmnopqrstuvwxyz")
    return "".join(arr)


def eval_regime(corpus: List[str], queries: List[Tuple[str, str]], fn) -> Tuple[float, float]:
    hits = 0
    t0 = time.perf_counter()
    for q, truth in queries:
        best_s = -1.0
        best_c = ""
        for c in corpus:
            sc = fn(q, c)
            if sc > best_s:
                best_s = sc
                best_c = c
        if best_c == truth:
            hits += 1
    ms = (time.perf_counter() - t0) * 1000.0
    return hits / len(queries), ms


def run_benchmark(out_dir: str) -> Dict:
    seeds = [401 + i for i in range(12)]
    algs = {
        "levenshtein": levenshtein_sim,
        "damerau_osa": damerau_osa_sim,
        "jaro_winkler": jaro_winkler_sim,
        "bigram_jaccard": bigram_jaccard_sim,
    }
    regimes = [
        ("transposition", corrupt_transposition),
        ("prefix_preserved", corrupt_suffix_typo),
        ("token_swap", corrupt_token_swap),
    ]
    summary: Dict[str, Dict] = {}
    for rname, corrupt_fn in regimes:
        recalls = {k: [] for k in algs}
        times = {k: [] for k in algs}
        for s in seeds:
            rng = random.Random(s)
            corpus = build_corpus(rng, size=80)
            sample = rng.sample(corpus, 30)
            queries = [(corrupt_fn(name, rng), name) for name in sample]
            for aname, afn in algs.items():
                r, ms = eval_regime(corpus, queries, afn)
                recalls[aname].append(r)
                times[aname].append(ms)
        summary[rname] = {
            aname: {
                "top1_recall": round(statistics.mean(recalls[aname]), 4),
                "time_ms": round(statistics.mean(times[aname]), 3),
            }
            for aname in algs
        }

    tr = summary["transposition"]
    pr = summary["prefix_preserved"]
    sw = summary["token_swap"]

    h1_dam_gain = (tr["damerau_osa"]["top1_recall"] - tr["levenshtein"]["top1_recall"]) * 100.0
    h1_jw_gain = (tr["jaro_winkler"]["top1_recall"] - tr["levenshtein"]["top1_recall"]) * 100.0
    h1_pass = (h1_dam_gain >= 5.0) or (h1_jw_gain >= 5.0)

    h2_gain = (pr["jaro_winkler"]["top1_recall"] - pr["bigram_jaccard"]["top1_recall"]) * 100.0
    h2_speed = pr["levenshtein"]["time_ms"] / pr["jaro_winkler"]["time_ms"]
    h2_pass = (h2_gain >= 5.0) and (h2_speed >= 1.5)

    h3_gain = (sw["bigram_jaccard"]["top1_recall"] - sw["jaro_winkler"]["top1_recall"]) * 100.0
    h3_pass = h3_gain >= 20.0

    passed = sum([h1_pass, h2_pass, h3_pass])
    verdict = "成立" if passed == 3 else ("部分成立" if passed >= 1 else "已否证")

    res = {
        "seeds": seeds,
        "regimes": summary,
        "hypotheses": {
            "H1_transposition_damerau_or_jw_gain_ge_5pp": {"pass": h1_pass, "damerau_pp": round(h1_dam_gain, 2), "jw_pp": round(h1_jw_gain, 2)},
            "H2_prefix_jw_beats_bigram_ge_5pp_and_faster_than_lev": {"pass": h2_pass, "jw_vs_bigram_pp": round(h2_gain, 2), "lev_over_jw_speedup": round(h2_speed, 2)},
            "H3_token_swap_bigram_beats_jw_ge_20pp": {"pass": h3_pass, "bigram_vs_jw_pp": round(h3_gain, 2)},
        },
        "official_verdict": verdict,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    v_en = {"成立": "Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=140)
    r_labels = ["Adjacent\nTranspositions", "Prefix-Preserved\nTail Typos", "Token Swap\n(First <-> Last)"]
    x = list(range(len(r_labels)))
    width = 0.19
    a_keys = ["levenshtein", "damerau_osa", "jaro_winkler", "bigram_jaccard"]
    a_names = ["Levenshtein", "Damerau-OSA", "Jaro-Winkler", "Bigram Jaccard"]
    colors = ["#64748b", "#3b82f6", "#f59e0b", "#10b981"]
    for idx, (ak, an, col) in enumerate(zip(a_keys, a_names, colors)):
        vals = [summary[rk][ak]["top1_recall"] * 100.0 for rk, _ in regimes]
        pos = [xi + (idx - 1.5) * width for xi in x]
        bars = ax.bar(pos, vals, width=width, label=an, color=col, alpha=0.92, edgecolor="#0f172a")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + 1.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=10)
    ax.set_ylabel("Top-1 Linkage Recall (%, 12 seeds)")
    ax.set_ylim(0, 118)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", ncol=2, fontsize=9, framealpha=0.92)
    ax.set_title(f"P15 Fuzzy String Record Linkage (12 Seeds) — Verdict: {v_en}", fontsize=11.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    return res


def run_self_test() -> None:
    assert abs(levenshtein_sim("kitten", "sitting") - (1 - 3/7)) < 1e-9
    assert abs(damerau_osa_sim("ca", "ac") - 0.5) < 1e-9
    assert abs(jaro_winkler_sim("martha", "marhta") - 0.9611111111) < 1e-5
    assert abs(bigram_jaccard_sim("john smith", "smith john") - (7 / 11)) < 1e-9
    print("PASS P15 self-test: Levenshtein, Damerau-OSA, Jaro-Winkler & Bigram Jaccard exact identities verified.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        out = os.path.dirname(os.path.abspath(__file__))
        r = run_benchmark(out)
        print(json.dumps(r, indent=2, ensure_ascii=False))
