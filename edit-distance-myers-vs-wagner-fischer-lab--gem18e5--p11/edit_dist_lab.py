#!/usr/bin/env python3
"""Exploratory R&D Lab P11: Edit Distance — Wagner-Fischer vs Banded Ukkonen vs Myers O(ND) vs Hirschberg.
Preregistered Hypotheses (12 seeds):
  H1 (near_identical, N=600, 2% edits): Myers O(ND) & Banded Ukkonen each use <= 10% of Wagner-Fischer DP ops,
     and Myers runs >= 5.0x faster in wall-clock than Wagner-Fischer.
  H2 (high_divergence, N=300, 80% edits): Myers O(ND) advantage collapses — Myers ops >= 35% of Wagner-Fischer
     OR Myers wall-clock speedup drops below 1.5x.
"""
import argparse, json, random, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def wagner_fischer(a: str, b: str) -> tuple[int, int]:
    n, m = len(a), len(b)
    prev = list(range(m + 1))
    ops = 0
    for i in range(1, n + 1):
        ai = a[i - 1]
        curr = [i] + [0] * m
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        ops += m
        prev = curr
    return prev[m], ops

def banded_ukkonen(a: str, b: str) -> tuple[int, int]:
    # Iterative doubling band width k for Levenshtein distance
    n, m = len(a), len(b)
    INF = n + m + 1
    k = max(abs(n - m), 4)
    total_ops = 0
    while True:
        prev = {j: j for j in range(0, min(m, k) + 1)}
        for i in range(1, n + 1):
            lo = max(0, i - k)
            hi = min(m, i + k)
            curr = {}
            ai = a[i - 1]
            for j in range(lo, hi + 1):
                if j == 0:
                    curr[0] = i
                else:
                    v_del = prev.get(j, INF) + 1
                    v_ins = curr.get(j - 1, INF) + 1
                    v_sub = prev.get(j - 1, INF) + (0 if ai == b[j - 1] else 1)
                    curr[j] = min(v_del, v_ins, v_sub)
                total_ops += 1
            prev = curr
        dist = prev.get(m, INF)
        if dist <= k or k >= max(n, m):
            return dist, total_ops
        k = min(max(n, m), k * 2)

def myers_ond_levenshtein(a: str, b: str) -> tuple[int, int]:
    # O(ND) diagonal-frontier Levenshtein (allows substitution as 1 edit)
    n, m = len(a), len(b)
    if a == b:
        return 0, n + 1
    max_d = n + m
    v = {0: 0}
    # initial snake on diagonal 0
    x = 0
    while x < n and x < m and a[x] == b[x]:
        x += 1
    v[0] = x
    ops = x + 1
    if x >= n and x >= m:
        return 0, ops
    for d in range(1, max_d + 1):
        nv = {}
        for k in range(-d, d + 1):
            best = -1
            # insertion from k+1: x stays same, y increases by 1
            if (k + 1) in v:
                best = max(best, v[k + 1])
            # deletion from k-1: x increases by 1
            if (k - 1) in v:
                best = max(best, v[k - 1] + 1)
            # substitution from k: x+1, y+1
            if k in v:
                best = max(best, v[k] + 1)
            if best < 0:
                continue
            x = best
            y = x - k
            if x > n or y > m or y < 0:
                continue
            while x < n and y < m and a[x] == b[y]:
                x += 1; y += 1; ops += 1
            ops += 1
            nv[k] = x
            if x == n and y == m:
                return d, ops
        v = nv
    return max_d, ops

def hirschberg_dist(a: str, b: str) -> tuple[int, int]:
    # Recursive space-optimal Hirschberg divide-and-conquer (computes midpoint split)
    ops = [0]
    def nw_score(s1: str, s2: str) -> list[int]:
        m = len(s2)
        prev = list(range(m + 1))
        for ch in s1:
            curr = [prev[0] + 1] + [0] * m
            for j in range(1, m + 1):
                c = 0 if ch == s2[j - 1] else 1
                curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + c)
            ops[0] += m
            prev = curr
        return prev
    def rec(s1: str, s2: str) -> int:
        n, m = len(s1), len(s2)
        if n == 0: return m
        if m == 0: return n
        if n == 1:
            ops[0] += m
            return m - 1 if s1[0] in s2 else m
        mid = n // 2
        sl = nw_score(s1[:mid], s2)
        sr = nw_score(s1[mid:][::-1], s2[::-1])[::-1]
        split = min(range(m + 1), key=lambda j: sl[j] + sr[j])
        return rec(s1[:mid], s2[:split]) + rec(s1[mid:], s2[split:])
    return rec(a, b), ops[0]

def gen_pair(rng: random.Random, n: int, edit_rate: float) -> tuple[str, str]:
    alpha = "ACGT"
    s = [rng.choice(alpha) for _ in range(n)]
    t = s[:]
    edits = max(1, int(n * edit_rate))
    for _ in range(edits):
        kind = rng.choice(("sub", "ins", "del"))
        if kind == "sub" and t:
            idx = rng.randrange(len(t))
            t[idx] = rng.choice([c for c in alpha if c != t[idx]])
        elif kind == "ins":
            t.insert(rng.randrange(len(t) + 1), rng.choice(alpha))
        elif kind == "del" and len(t) > 1:
            t.pop(rng.randrange(len(t)))
    return "".join(s), "".join(t)

def run_experiment(seeds: int = 12) -> dict:
    methods = [
        ("Wagner_Fischer", wagner_fischer),
        ("Banded_Ukkonen", banded_ukkonen),
        ("Myers_OND", myers_ond_levenshtein),
        ("Hirschberg_DC", hirschberg_dist),
    ]
    scenarios = {
        "near_identical": (600, 0.02),
        "high_divergence": (300, 0.80),
    }
    summary = {}
    for sc_name, (n, rate) in scenarios.items():
        agg = {m: {"ops": [], "ms": [], "dist": []} for m, _ in methods}
        for sd in range(seeds):
            a, b = gen_pair(random.Random(1000 + sd), n, rate)
            ref_d = None
            for mname, fn in methods:
                t0 = time.perf_counter()
                d, ops = fn(a, b)
                dt = (time.perf_counter() - t0) * 1000.0
                if ref_d is None:
                    ref_d = d
                else:
                    assert d == ref_d, f"Distance mismatch on {sc_name} seed {sd}: {mname}={d} vs {ref_d}"
                agg[mname]["ops"].append(ops)
                agg[mname]["ms"].append(dt)
                agg[mname]["dist"].append(d)
        summary[sc_name] = {
            m: {
                "mean_ops": round(float(np.mean(v["ops"])), 1),
                "mean_ms": round(float(np.mean(v["ms"])), 3),
                "mean_dist": round(float(np.mean(v["dist"])), 1),
            }
            for m, v in agg.items()
        }
    ni = summary["near_identical"]
    hd = summary["high_divergence"]
    derived = {
        "h1_near_myers_vs_wf_ops_pct": round(100.0 * ni["Myers_OND"]["mean_ops"] / ni["Wagner_Fischer"]["mean_ops"], 2),
        "h1_near_banded_vs_wf_ops_pct": round(100.0 * ni["Banded_Ukkonen"]["mean_ops"] / ni["Wagner_Fischer"]["mean_ops"], 2),
        "h1_near_myers_speedup_x": round(ni["Wagner_Fischer"]["mean_ms"] / max(1e-6, ni["Myers_OND"]["mean_ms"]), 2),
        "h2_high_myers_vs_wf_ops_pct": round(100.0 * hd["Myers_OND"]["mean_ops"] / hd["Wagner_Fischer"]["mean_ops"], 2),
        "h2_high_myers_speedup_x": round(hd["Wagner_Fischer"]["mean_ms"] / max(1e-6, hd["Myers_OND"]["mean_ms"]), 2),
    }
    return {"seeds": seeds, "summary": summary, "derived": derived}

def save_plot(res: dict, out_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    names = ["Wagner\nFischer", "Banded\nUkkonen", "Myers\nO(ND)", "Hirschberg\nD&C"]
    keys = ["Wagner_Fischer", "Banded_Ukkonen", "Myers_OND", "Hirschberg_DC"]
    colors = ["#2563eb", "#f59e0b", "#16a34a", "#dc2626"]
    for ax, sc, title in [
        (axes[0], "near_identical", "Near-Identical Strings (N=600, 2% edits)"),
        (axes[1], "high_divergence", "High-Divergence Strings (N=300, 80% edits)"),
    ]:
        vals = [res["summary"][sc][k]["mean_ms"] for k in keys]
        bars = ax.bar(names, vals, color=colors, width=0.58)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean Runtime (ms)")
        ax.set_ylim(0, max(vals) * 1.24)
        ax.grid(axis="y", alpha=0.25)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v + max(vals)*0.02, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold")
    fig.suptitle("Edit Distance Benchmark: Wagner-Fischer vs Banded vs Myers O(ND) vs Hirschberg (12 Seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_path)
    plt.close(fig)

def self_test() -> int:
    for a, b in [("kitten", "sitting"), ("ACGTACGT", "ACGTTCG"), ("", "abc"), ("abcdef", "abcdef")]:
        d1, _ = wagner_fischer(a, b)
        d2, _ = banded_ukkonen(a, b)
        d3, _ = myers_ond_levenshtein(a, b)
        d4, _ = hirschberg_dist(a, b)
        assert d1 == d2 == d3 == d4, (a, b, d1, d2, d3, d4)
    print("edit_dist_lab self-test: PASS (all 4 edit distance algorithms agree exactly)")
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
