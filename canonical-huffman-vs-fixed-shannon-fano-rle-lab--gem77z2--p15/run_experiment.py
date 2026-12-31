#!/usr/bin/env python3
"""P15: Canonical Huffman vs Shannon-Fano vs Fixed-5bit vs RLE Coding Lab (Batch 77)."""
import heapq
import json
import math
import random
from collections import Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7701, 7713))
T_CRIT = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}

ALPHABET = 32
N_SYM = 8000

def gen_stream(regime, seed):
    rng = random.Random(seed)
    if regime == "Zipf-1.2 Skewed":
        weights = [1.0 / ((i + 1) ** 1.2) for i in range(ALPHABET)]
        return rng.choices(range(ALPHABET), weights=weights, k=N_SYM)
    elif regime == "Markov Bursty":
        out = [rng.randrange(ALPHABET)]
        for _ in range(N_SYM - 1):
            if rng.random() < 0.82:
                out.append(out[-1])
            else:
                out.append(rng.randrange(ALPHABET))
        return out
    else:
        weights = [1.0 + rng.uniform(-0.08, 0.08) for _ in range(ALPHABET)]
        return rng.choices(range(ALPHABET), weights=weights, k=N_SYM)

def canonical_huffman_codes(freqs):
    if len(freqs) == 1:
        return {next(iter(freqs)): "0"}
    uid = 0
    tree = [(w, uid := uid + 1, sym) for sym, w in freqs.items()]
    heapq.heapify(tree)
    while len(tree) > 1:
        w1, _, n1 = heapq.heappop(tree)
        w2, _, n2 = heapq.heappop(tree)
        uid += 1
        heapq.heappush(tree, (w1 + w2, uid, (n1, n2)))
    lengths = {}
    def walk(node, d):
        if isinstance(node, int):
            lengths[node] = d
        else:
            walk(node[0], d + 1); walk(node[1], d + 1)
    walk(tree[0][2], 0)
    # Canonical assignment
    ordered = sorted(lengths.items(), key=lambda kv: (kv[1], kv[0]))
    codes = {}
    code_val = 0
    prev_len = 0
    for sym, length in ordered:
        code_val <<= (length - prev_len)
        codes[sym] = format(code_val, f"0{length}b")
        code_val += 1
        prev_len = length
    return codes

def shannon_fano_codes(freqs):
    items = sorted(freqs.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(items) == 1:
        return {items[0][0]: "0"}
    codes = {s: "" for s, _ in items}
    def split(sub):
        if len(sub) <= 1:
            return
        total = sum(w for _, w in sub)
        acc = 0
        best_i = 1
        best_diff = total
        for i in range(1, len(sub)):
            acc += sub[i - 1][1]
            diff = abs(total - 2 * acc)
            if diff < best_diff:
                best_diff = diff
                best_i = i
        for s, _ in sub[:best_i]: codes[s] += "0"
        for s, _ in sub[best_i:]: codes[s] += "1"
        split(sub[:best_i]); split(sub[best_i:])
    split(items)
    return codes

def roundtrip_prefix(stream, codes):
    bits = "".join(codes[s] for s in stream)
    rev = {c: s for s, c in codes.items()}
    dec = []
    buf = ""
    for b in bits:
        buf += b
        if buf in rev:
            dec.append(rev[buf]); buf = ""
    assert dec == stream and buf == ""
    return len(bits) / len(stream)

def rle_bits_per_sym(stream):
    # Encode runs as (5-bit symbol, 8-bit run length 1..255) = 13 bits per run
    runs = []
    cur = stream[0]; cnt = 1
    for s in stream[1:]:
        if s == cur and cnt < 255:
            cnt += 1
        else:
            runs.append((cur, cnt)); cur = s; cnt = 1
    runs.append((cur, cnt))
    dec = []
    for s, c in runs:
        dec.extend([s] * c)
    assert dec == stream
    return (len(runs) * 13.0) / len(stream)

def shannon_entropy(freqs, n):
    return -sum((c / n) * math.log2(c / n) for c in freqs.values())

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        t = 0.0 if abs(m) <= 1e-18 else (1e9 if m > 0 else -1e9)
    else:
        t = m / math.sqrt(var / len(d))
    return m, t, abs(t) > T_CRIT

def main():
    regimes = ["Zipf-1.2 Skewed", "Markov Bursty", "Near-Uniform"]
    summary = {}
    for reg in regimes:
        b_huf, b_sf, b_rle, b_fix, h_ent = [], [], [], [], []
        for s in SEEDS:
            st = gen_stream(reg, s)
            freqs = Counter(st)
            h_ent.append(shannon_entropy(freqs, len(st)))
            b_huf.append(roundtrip_prefix(st, canonical_huffman_codes(freqs)))
            b_sf.append(roundtrip_prefix(st, shannon_fano_codes(freqs)))
            b_rle.append(rle_bits_per_sym(st))
            b_fix.append(5.0)
        d_hs, t_hs, sig_hs = paired_t(b_huf, b_sf)
        d_hr, t_hr, sig_hr = paired_t(b_huf, b_rle)
        summary[reg] = {
            "entropy_bps": float(np.mean(h_ent)),
            "huffman_bps": float(np.mean(b_huf)),
            "shannon_fano_bps": float(np.mean(b_sf)),
            "rle_bps": float(np.mean(b_rle)),
            "fixed5_bps": 5.0,
            "huf_minus_sf_bps": float(d_hs), "t_huf_vs_sf": float(t_hs), "sig_huf_vs_sf": bool(sig_hs),
            "huf_minus_rle_bps": float(d_hr), "t_huf_vs_rle": float(t_hr), "sig_huf_vs_rle": bool(sig_hr),
        }

    # Note: On Markov Bursty (p_stay=0.82), RLE exploits temporal runs and beats memoryless Huffman!
    huf_beats_rle_markov = summary["Markov Bursty"]["huffman_bps"] < summary["Markov Bursty"]["rle_bps"]
    huf_beats_all_zipf = (summary["Zipf-1.2 Skewed"]["huffman_bps"] < summary["Zipf-1.2 Skewed"]["shannon_fano_bps"] and
                          summary["Zipf-1.2 Skewed"]["huffman_bps"] < summary["Zipf-1.2 Skewed"]["rle_bps"] and
                          summary["Zipf-1.2 Skewed"]["huffman_bps"] < 5.0)
    verdict = "有条件成立" if (huf_beats_all_zipf and not huf_beats_rle_markov) else ("成立" if (huf_beats_all_zipf and huf_beats_rle_markov) else "部分成立")

    p_same = 0.82 + 0.18 / ALPHABET; p_other = 0.18 / ALPHABET; h_markov = -(p_same * math.log2(p_same) + (ALPHABET - 1) * p_other * math.log2(p_other))
    out = {"project": "P15-canonical-huffman-vs-sf-fixed-rle", "seeds": len(SEEDS), "stream_len": N_SYM, "markov_true_entropy_rate_bps": round(h_markov, 4), "verdict": verdict, "regimes": summary}
    Path("canonical-huffman-vs-fixed-shannon-fano-rle-lab--gem77z2--p15/results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=150)
    x = np.arange(len(regimes))
    w = 0.20
    axes[0].bar(x - 1.5*w, [summary[r]["huffman_bps"] for r in regimes], w, label="Canonical Huffman", color="#2563eb")
    axes[0].bar(x - 0.5*w, [summary[r]["shannon_fano_bps"] for r in regimes], w, label="Shannon-Fano", color="#0891b2")
    axes[0].bar(x + 0.5*w, [summary[r]["rle_bps"] for r in regimes], w, label="RLE (5+8b)", color="#ea580c")
    axes[0].bar(x + 1.5*w, [summary[r]["fixed5_bps"] for r in regimes], w, label="Fixed-5bit", color="#64748b")
    axes[0].plot(x, [summary[r]["entropy_bps"] for r in regimes], "k--o", lw=1.2, label="1st-order Entropy H")
    axes[0].set_xticks(x); axes[0].set_xticklabels(["Zipf-1.2\nSkewed", "Markov\nBursty", "Near-\nUniform"], fontsize=8.5)
    axes[0].set_ylabel("Bits / Symbol"); axes[0].set_title("Compression Rate Across Regimes")
    axes[0].legend(fontsize=7.2); axes[0].grid(axis="y", alpha=0.3)

    red_huf = [summary[r]["huffman_bps"] - summary[r]["entropy_bps"] for r in regimes]
    red_sf = [summary[r]["shannon_fano_bps"] - summary[r]["entropy_bps"] for r in regimes]
    axes[1].bar(x - 0.18, red_huf, 0.35, label="Huffman - H", color="#2563eb")
    axes[1].bar(x + 0.18, red_sf, 0.35, label="Shannon-Fano - H", color="#0891b2")
    axes[1].set_xticks(x); axes[1].set_xticklabels(["Zipf-1.2", "Markov", "Uniform"], fontsize=8.5)
    axes[1].set_ylabel("Redundancy Over Entropy (bits/sym)"); axes[1].set_title("Prefix-Code Redundancy Gap")
    axes[1].legend(fontsize=8); axes[1].grid(axis="y", alpha=0.3)

    cr_huf = [5.0 / summary[r]["huffman_bps"] for r in regimes]
    cr_rle = [5.0 / summary[r]["rle_bps"] for r in regimes]
    axes[2].bar(x - 0.18, cr_huf, 0.35, label="Huffman vs Fixed-5b", color="#2563eb")
    axes[2].bar(x + 0.18, cr_rle, 0.35, label="RLE vs Fixed-5b", color="#ea580c")
    axes[2].axhline(1.0, color="#334155", ls="--", lw=1)
    axes[2].set_xticks(x); axes[2].set_xticklabels(["Zipf-1.2", "Markov", "Uniform"], fontsize=8.5)
    axes[2].set_ylabel("Compression Ratio (>1 = smaller)"); axes[2].set_title("Memoryless vs Run-Aware Tradeoff")
    axes[2].legend(fontsize=8); axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P15 Entropy Coding Lab: Canonical Huffman vs Baselines | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig("canonical-huffman-vs-fixed-shannon-fano-rle-lab--gem77z2--p15/benchmark_plot.png")
    print(f"P15 DONE | verdict={verdict} | Zipf: Huf={summary['Zipf-1.2 Skewed']['huffman_bps']:.3f} SF={summary['Zipf-1.2 Skewed']['shannon_fano_bps']:.3f} | Markov: Huf={summary['Markov Bursty']['huffman_bps']:.3f} RLE={summary['Markov Bursty']['rle_bps']:.3f}")

if __name__ == "__main__":
    main()
