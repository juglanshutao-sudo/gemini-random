#!/usr/bin/env python3
"""Exploratory R&D (P13): Golomb-Rice vs Canonical Huffman, Elias Gamma & Fixed-Width Coding.
All 4 codecs verified strictly lossless (encode -> decode == input) across all 12 seeds and 3 regimes.
"""
import heapq, json, math, os
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
N_SYM = 2000

def golomb_rice_encode(seq, k):
    bits = []
    # 5-bit header storing k (0..31)
    bits.append(f"{k:05b}")
    for x in seq:
        q = x >> k
        r = x & ((1 << k) - 1)
        bits.append("1" * q + "0")
        if k > 0:
            bits.append(f"{r:0{k}b}")
    return "".join(bits)

def golomb_rice_decode(bitstr, n):
    k = int(bitstr[:5], 2)
    i = 5
    out = []
    for _ in range(n):
        q = 0
        while bitstr[i] == "1":
            q += 1
            i += 1
        i += 1  # skip '0'
        if k > 0:
            r = int(bitstr[i:i+k], 2)
            i += k
        else:
            r = 0
        out.append((q << k) | r)
    return out

def best_golomb_rice_bits(seq):
    # Choose k in 0..8 minimizing total bits (header included)
    best_b, best_k = None, 0
    for k in range(0, 9):
        enc = golomb_rice_encode(seq, k)
        if best_b is None or len(enc) < len(best_b):
            best_b, best_k = enc, k
    dec = golomb_rice_decode(best_b, len(seq))
    assert dec == seq, "Golomb-Rice round-trip failed!"
    return len(best_b) / len(seq)

def huffman_bits(seq):
    freq = Counter(seq)
    if len(freq) == 1:
        sym = next(iter(freq))
        codes = {sym: "0"}
    else:
        heap = [[wt, [sym, ""]] for sym, wt in freq.items()]
        heapq.heapify(heap)
        while len(heap) > 1:
            lo = heapq.heappop(heap)
            hi = heapq.heappop(heap)
            for p in lo[1:]: p[1] = "0" + p[1]
            for p in hi[1:]: p[1] = "1" + p[1]
            heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
        codes = {sym: code for sym, code in heap[0][1:]}
    payload = "".join(codes[x] for x in seq)
    rev = {v: k for k, v in codes.items()}
    # Decode & verify lossless
    dec, buf = [], []
    for ch in payload:
        buf.append(ch)
        s = "".join(buf)
        if s in rev:
            dec.append(rev[s])
            buf.clear()
    assert dec == seq, "Huffman round-trip failed!"
    assert max(seq) < 4096, "Symbol exceeds 12-bit canonical header range"
    # Choose smaller of dense canonical length array (for small max symbol) vs sparse (symbol, len) header
    dense_hdr = 12 + (max(seq) + 1) * 5
    sparse_hdr = 12 + len(freq) * 17
    header_bits = min(dense_hdr, sparse_hdr)
    return (header_bits + len(payload)) / len(seq)

def elias_gamma_bits(seq):
    bits = []
    for x in seq:
        v = x + 1  # shift >=0 to >=1
        b = bin(v)[2:]
        bits.append("0" * (len(b) - 1) + b)
    s = "".join(bits)
    # Decode & verify
    i, dec = 0, []
    while i < len(s):
        z = 0
        while s[i] == "0":
            z += 1
            i += 1
        val = int(s[i:i+z+1], 2) - 1
        i += z + 1
        dec.append(val)
    assert dec == seq, "Elias Gamma round-trip failed!"
    return len(s) / len(seq)

def fixed_width_bits(seq):
    mx = max(seq) if seq else 0
    w = max(1, mx.bit_length())
    enc = f"{w:05b}" + "".join(f"{x:0{w}b}" for x in seq)
    w2 = int(enc[:5], 2)
    dec = [int(enc[5 + i*w2 : 5 + (i+1)*w2], 2) for i in range(len(seq))]
    assert dec == seq, "Fixed-width round-trip failed!"
    return len(enc) / len(seq)

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = float(np.std(d, ddof=1))
    return 0.0 if sd < 1e-12 else float(np.mean(d)) / (sd / math.sqrt(len(d)))

def gen_regime(name, seed):
    rng = np.random.default_rng(seed)
    if name == "R1_Geometric_p015":
        return [int(x) for x in (rng.geometric(0.15, size=N_SYM) - 1)]
    elif name == "R2_HeavyTail_Zipf18":
        vals = rng.zipf(1.8, size=N_SYM) - 1
        return [int(min(v, 511)) for v in vals]
    else:
        return [int(x) for x in rng.integers(0, 64, size=N_SYM)]

def main():
    regimes = ["R1_Geometric_p015", "R2_HeavyTail_Zipf18", "R3_Uniform_0_63"]
    methods = [
        ("GolombRice", best_golomb_rice_bits),
        ("Huffman", huffman_bits),
        ("EliasGamma", elias_gamma_bits),
        ("FixedWidth", fixed_width_bits),
    ]
    summary = {}
    for rname in regimes:
        per_m = {m: [] for m, _ in methods}
        for s in SEEDS:
            seq = gen_regime(rname, s)
            for m, fn in methods:
                per_m[m].append(fn(seq))
        summary[rname] = {
            "means": {m: float(np.mean(per_m[m])) for m, _ in methods},
            "stds": {m: float(np.std(per_m[m], ddof=1)) for m, _ in methods},
            "t_gr_vs_huff": paired_t(per_m["GolombRice"], per_m["Huffman"]),
            "t_gr_vs_eg": paired_t(per_m["GolombRice"], per_m["EliasGamma"]),
            "t_gr_vs_fw": paired_t(per_m["GolombRice"], per_m["FixedWidth"]),
        }
        print(f"=== {rname} ===")
        for m, _ in methods:
            print(f"  {m:11s}: {summary[rname]['means'][m]:.3f} +- {summary[rname]['stds'][m]:.3f} bps")
        print(f"  t(GR-Huff)={summary[rname]['t_gr_vs_huff']:.3f}  t(GR-EG)={summary[rname]['t_gr_vs_eg']:.3f}  t(GR-FW)={summary[rname]['t_gr_vs_fw']:.3f}")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=140)
    mnames = [m for m, _ in methods]
    colors = ["#2ea043", "#58a6ff", "#d29922", "#8b949e"]
    for ax, rname in zip(axes, regimes):
        means = [summary[rname]["means"][m] for m in mnames]
        stds = [summary[rname]["stds"][m] for m in mnames]
        bars = ax.bar(mnames, means, yerr=stds, capsize=4, color=colors, edgecolor="#111")
        ax.set_title(f"{rname}\nBits per Symbol (lower better)", fontsize=9.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width()/2, v + max(stds)*0.2 + 0.12, f"{v:.2f}", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P13: Golomb-Rice vs Huffman, Elias Gamma & Fixed-Width (12 Seeds, N={N_SYM}, Lossless Verified)", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close()

if __name__ == "__main__":
    main()
