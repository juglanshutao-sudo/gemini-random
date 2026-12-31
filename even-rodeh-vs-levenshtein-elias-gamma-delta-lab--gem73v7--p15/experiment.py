#!/usr/bin/env python3
"""Exploratory R&D (P15): Even-Rodeh Universal Coding vs Levenshtein Coding, Elias Gamma & Elias Delta."""
import json, math, random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7361, 7373))  # 12 seeds
N_SAMPLES = 5000
T_CRIT = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}


# All universal codes here encode positive integers n >= 1 (we also verify lossless round-trip!)

def enc_elias_gamma(n):
    assert n >= 1
    b = bin(n)[2:]
    return "0" * (len(b) - 1) + b

def dec_elias_gamma(bits):
    res = []; i = 0; L = len(bits)
    while i < L:
        z = 0
        while bits[i] == "0":
            z += 1; i += 1
        val = int(bits[i:i + z + 1], 2)
        i += z + 1
        res.append(val)
    return res

def enc_elias_delta(n):
    assert n >= 1
    b = bin(n)[2:]
    return enc_elias_gamma(len(b)) + b[1:]

def dec_elias_delta(bits):
    res = []; i = 0; L = len(bits)
    while i < L:
        z = 0
        while bits[i] == "0":
            z += 1; i += 1
        k = int(bits[i:i + z + 1], 2)
        i += z + 1
        val = int("1" + bits[i:i + k - 1], 2)
        i += k - 1
        res.append(val)
    return res

def enc_even_rodeh(n):
    # Standard Even-Rodeh (1978) for n >= 1 (map n -> n-1 for 0-based or encode n>=1 directly):
    # For n in {0..3}: 3-bit binary; here we encode positive integers n >= 1 by encoding n directly:
    # 1->001, 2->010, 3->011 (3 bits); for n >= 4: prepend binary lengths >=3 ending with '0'
    assert n >= 1
    if n < 4:
        return format(n, "03b")
    parts = ["0"]
    cur = n
    while cur >= 4:
        b = bin(cur)[2:]
        parts.append(b)
        cur = len(b)
    parts.reverse()
    return "".join(parts)

def dec_even_rodeh(bits):
    res = []; i = 0; L = len(bits)
    while i < L:
        if bits[i] == "0":
            res.append(int(bits[i:i+3], 2))
            i += 3
        else:
            cur = int(bits[i:i+3], 2)
            i += 3
            while bits[i] != "0":
                nxt = int(bits[i:i+cur], 2)
                i += cur
                cur = nxt
            i += 1  # consume terminating '0'
            res.append(cur)
    return res

def enc_levenshtein(n):
    # Levenshtein (1968) universal code for non-negative integers; encode m = n - 1 >= 0
    m = n - 1
    if m == 0:
        return "0"
    parts = []
    c = 1
    cur = m
    while cur > 0:
        b = bin(cur)[2:]
        parts.append(b[1:])
        cur = len(b) - 1
        if cur > 0:
            c += 1
    parts.reverse()
    return "1" * c + "0" + "".join(parts)

def dec_levenshtein(bits):
    res = []; i = 0; L = len(bits)
    while i < L:
        c = 0
        while bits[i] == "1":
            c += 1; i += 1
        i += 1  # skip '0'
        if c == 0:
            res.append(1)
        else:
            val = 1
            for _ in range(c - 1):
                nxt = int("1" + bits[i:i+val], 2)
                i += val
                val = nxt
            res.append(val + 1)
    return res

def gen_dist(regime, seed):
    rng = random.Random(seed)
    if regime == "geometric_small":
        # Small integers heavily concentrated at 1..8
        return [int(math.floor(math.log(1.0 - rng.random()) / math.log(0.6))) + 1 for _ in range(N_SAMPLES)]
    elif regime == "zipf_medium":
        # Power-law / Zipf-like across 1..10000
        return [max(1, int(math.exp(rng.uniform(0, 9.2)))) for _ in range(N_SAMPLES)]
    elif regime == "heavy_tail_huge":
        # Very large integers 2^12 .. 2^32
        return [1 + int(2 ** rng.uniform(12, 32)) for _ in range(N_SAMPLES)]
    raise ValueError(regime)

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
    else:
        t_val = mean_d / math.sqrt(var_d / n)
    return mean_d, t_val, abs(t_val) > T_CRIT

def main():
    codes = [
        ("EvenRodeh", enc_even_rodeh, dec_even_rodeh),
        ("Levenshtein", enc_levenshtein, dec_levenshtein),
        ("EliasGamma", enc_elias_gamma, dec_elias_gamma),
        ("EliasDelta", enc_elias_delta, dec_elias_delta),
    ]
    # Round-trip sanity check on 1..500 + huge ints
    test_vals = list(range(1, 501)) + [4095, 4096, 65535, 10**6, 2**31]
    for cname, enc, dec in codes:
        stream = "".join(enc(v) for v in test_vals)
        assert dec(stream) == test_vals, f"Round-trip failed for {cname}"

    regimes = ["geometric_small", "zipf_medium", "heavy_tail_huge"]
    out = {"seeds": SEEDS, "n_samples": N_SAMPLES, "t_crit": T_CRIT, "regimes": {}}

    for reg in regimes:
        bpi = {c[0]: [] for c in codes}
        for seed in SEEDS:
            vals = gen_dist(reg, seed)
            for cname, enc, _ in codes:
                total_bits = sum(len(enc(v)) for v in vals)
                bpi[cname].append(total_bits / len(vals))
        summary = {
            c[0]: {"mean_bpi": round(float(np.mean(bpi[c[0]])), 3), "std_bpi": round(float(np.std(bpi[c[0]], ddof=1)), 3)}
            for c in codes
        }
        md_d, t_d, sig_d = paired_t(bpi["EvenRodeh"], bpi["EliasDelta"])
        md_l, t_l, sig_l = paired_t(bpi["EvenRodeh"], bpi["Levenshtein"])
        out["regimes"][reg] = {
            "summary": summary,
            "er_vs_delta": {"mean_diff_bpi": round(md_d, 3), "t_stat": round(t_d, 3), "significant": sig_d},
            "er_vs_lev": {"mean_diff_bpi": round(md_l, 3), "t_stat": round(t_l, 3), "significant": sig_l},
            "er_beats_delta": bool(md_d < 0 and sig_d),
        }

    # Hypothesis: Even-Rodeh achieves strictly fewer bits/int than Elias Delta across all 3 regimes
    wins = [r for r in regimes if out["regimes"][r]["er_beats_delta"]]
    if len(wins) == len(regimes):
        verdict = "成立"
    elif len(wins) >= 1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"
    out["verdict"] = verdict
    out["er_beats_delta_regimes"] = wins

    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=150)
    names = [c[0] for c in codes]
    colors = ["#2563eb", "#7c3aed", "#f97316", "#10b981"]
    titles = ["Geometric Small (p=0.4)", "Log-Uniform / Zipf Mid", "Heavy-Tail Huge (2^12..2^32)"]
    for ax, reg, title in zip(axes, regimes, titles):
        means = [out["regimes"][reg]["summary"][n]["mean_bpi"] for n in names]
        stds = [out["regimes"][reg]["summary"][n]["std_bpi"] for n in names]
        bars = ax.bar(range(len(names)), means, yerr=stds, capsize=4, color=colors, alpha=0.88)
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels(["Even-Rodeh", "Levenshtein", "Elias-Gamma", "Elias-Delta"], rotation=14, fontsize=9)
        ax.set_ylabel("Mean Bits / Integer")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.24)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P15 Universal Integer Codes (12 seeds) | Verdict: {EN_VERDICT[verdict]}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P15 DONE | verdict={verdict} | er_beats_delta={wins}")
    for reg in regimes:
        print(" ", reg, out["regimes"][reg]["er_vs_delta"], {k: v["mean_bpi"] for k, v in out["regimes"][reg]["summary"].items()})

if __name__ == "__main__":
    main()
