#!/usr/bin/env python3
"""
Batch 87 P15 Exploratory R&D:
tANS (Table-based Asymmetric Numeral Systems / Finite State Entropy, Duda 2014)
vs Canonical Huffman vs Run-Length Encoding (RLE) vs Raw 3-bit Fixed-Width Coding
across 3 source regimes (12 seeds, N=4096 symbols, K=8 alphabet, L=256 tANS table).
"""
import heapq
import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(12))
N_SYMBOLS = 4096
ALPHABET_K = 8
TANS_L = 256
TANS_R = 8  # log2(256)
T_CRIT_DF11 = 2.201


def paired_t_df11(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = a - b
    n = len(d)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9),
            "df": n - 1,
            "significant_p05": bool(abs(mean_d) > 1e-18),
            "deterministic": True,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": float(t_stat),
        "df": n - 1,
        "significant_p05": bool(abs(t_stat) > T_CRIT_DF11),
        "deterministic": False,
    }


def shannon_entropy_empirical(data):
    counts = np.bincount(data, minlength=ALPHABET_K)
    probs = counts[counts > 0] / len(data)
    return float(-np.sum(probs * np.log2(probs)))


# --- 1. tANS (FSE) Exact Lossless Coder ---
def normalize_freqs(counts, L=TANS_L):
    """Quantize symbol counts to sum to L with every present symbol >= 1."""
    total = int(np.sum(counts))
    freqs = [0] * ALPHABET_K
    present = [i for i in range(ALPHABET_K) if counts[i] > 0]
    raw = [max(1, int(round(counts[i] * L / total))) if counts[i] > 0 else 0 for i in range(ALPHABET_K)]
    diff = L - sum(raw)
    while diff != 0:
        if diff > 0:
            # Add to symbol with largest fractional deficit
            best = max(present, key=lambda i: (counts[i] * L / total) - raw[i])
            raw[best] += 1
            diff -= 1
        else:
            # Subtract from symbol with raw > 1 and smallest fractional deficit
            cands = [i for i in present if raw[i] > 1]
            best = min(cands, key=lambda i: (counts[i] * L / total) - raw[i])
            raw[best] -= 1
            diff += 1
    return raw


def build_tans_tables(freqs, L=TANS_L, R=TANS_R):
    # Spread symbols across table [0..L-1] using Duda's step (5/8 L + 3)
    step = (L >> 1) + (L >> 3) + 3
    mask = L - 1
    pos = 0
    spread = [0] * L
    for s in range(ALPHABET_K):
        for _ in range(freqs[s]):
            spread[pos] = s
            pos = (pos + step) & mask

    # Build decode table & inverse encode mapping
    next_occ = list(freqs)
    dec_sym = [0] * L
    dec_nb = [0] * L
    dec_new_x = [0] * L

    # Encoding: for each symbol s and state x in [L, 2L-1], we precompute (nb_bits, next_state)
    # Using exact table bijection: for each slot i in [0..L-1], s = spread[i], y = next_occ[s]++
    # Encoding symbol s from reduced state y produces state X = L + i.
    # For any full state x in [L, 2L-1], shift right by nb bits so y = (x >> nb) is in [freqs[s], 2*freqs[s]-1].
    y_to_state = [{} for _ in range(ALPHABET_K)]
    for i in range(L):
        s = spread[i]
        y = next_occ[s]
        next_occ[s] += 1
        y_to_state[s][y] = L + i
        nb = R - (y.bit_length() - 1)
        dec_sym[i] = s
        dec_nb[i] = nb
        dec_new_x[i] = y << nb

    enc_nb = [[0] * L for _ in range(ALPHABET_K)]
    enc_next = [[0] * L for _ in range(ALPHABET_K)]
    for s in range(ALPHABET_K):
        f = freqs[s]
        if f == 0:
            continue
        for idx in range(L):
            x = L + idx
            nb = 0
            y = x
            while y >= 2 * f:
                y >>= 1
                nb += 1
            enc_nb[s][idx] = nb
            enc_next[s][idx] = y_to_state[s][y]
    return enc_nb, enc_next, dec_sym, dec_nb, dec_new_x


def tans_roundtrip(data):
    counts = np.bincount(data, minlength=ALPHABET_K)
    freqs = normalize_freqs(counts)
    t0 = time.perf_counter()
    enc_nb, enc_next, dec_sym, dec_nb, dec_new_x = build_tans_tables(freqs)

    # Encode backward so decode reads forward cleanly
    state = TANS_L
    bits = []
    for s in reversed(data):
        idx = state - TANS_L
        nb = enc_nb[s][idx]
        if nb:
            # Push bits LSB first
            val = state
            for _ in range(nb):
                bits.append(val & 1)
                val >>= 1
        state = enc_next[s][idx]
    final_state = state

    # Decode forward
    x = final_state
    bit_pos = len(bits)
    decoded = [0] * len(data)
    for i in range(len(data)):
        slot = x - TANS_L
        decoded[i] = dec_sym[slot]
        nb = dec_nb[slot]
        add = 0
        for _ in range(nb):
            bit_pos -= 1
            add = (add << 1) | bits[bit_pos]
        x = dec_new_x[slot] + add
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert decoded == list(data), "tANS roundtrip mismatch!"
    # Total bits = payload bits + 8-bit final state + 8*8-bit quantized freq header
    total_bits = len(bits) + TANS_R + ALPHABET_K * 8
    return total_bits / len(data), elapsed_ms


# --- 2. Canonical Huffman Exact Lossless Coder ---
def huffman_roundtrip(data):
    counts = np.bincount(data, minlength=ALPHABET_K)
    t0 = time.perf_counter()
    # Build Huffman binary tree
    heap = []
    uid = 0
    for s in range(ALPHABET_K):
        if counts[s] > 0:
            heapq.heappush(heap, (int(counts[s]), uid, s))
            uid += 1
    while len(heap) > 1:
        c1, _, n1 = heapq.heappop(heap)
        c2, _, n2 = heapq.heappop(heap)
        heapq.heappush(heap, (c1 + c2, uid, (n1, n2)))
        uid += 1
    root = heap[0][2]
    codes = {}

    def walk(node, prefix):
        if isinstance(node, int):
            codes[node] = prefix if prefix else "0"
        else:
            walk(node[0], prefix + "0")
            walk(node[1], prefix + "1")

    walk(root, "")
    bitstr = "".join(codes[int(s)] for s in data)
    # Decode
    rev = {v: k for k, v in codes.items()}
    decoded = []
    buf = ""
    for ch in bitstr:
        buf += ch
        if buf in rev:
            decoded.append(rev[buf])
            buf = ""
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert decoded == list(data), "Huffman roundtrip mismatch!"
    # Payload bits + canonical length header (8 * 4 bits = 32 bits)
    total_bits = len(bitstr) + ALPHABET_K * 4
    return total_bits / len(data), elapsed_ms


# --- 3. Run-Length Encoding (RLE) Exact Lossless Coder ---
def rle_roundtrip(data):
    t0 = time.perf_counter()
    runs = []
    i = 0
    n = len(data)
    while i < n:
        s = int(data[i])
        run = 1
        while i + run < n and int(data[i + run]) == s and run < 255:
            run += 1
        runs.append((s, run))
        i += run
    # Decode
    decoded = []
    for s, run in runs:
        decoded.extend([s] * run)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert decoded == list(data), "RLE roundtrip mismatch!"
    # Each run takes 3 bits (symbol) + 8 bits (run length 1..255) = 11 bits
    total_bits = len(runs) * 11
    return total_bits / len(data), elapsed_ms


# --- 4. Raw 3-bit Fixed-Width Coder ---
def raw_roundtrip(data):
    t0 = time.perf_counter()
    packed = bytes(int(s) for s in data)
    unpacked = list(packed)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert unpacked == list(data)
    return 3.0, elapsed_ms


def generate_stream(regime, seed):
    rng = np.random.default_rng(5050 + seed * 71)
    if regime == "skewed_non_dyadic":
        probs = np.array([0.72, 0.14, 0.06, 0.03, 0.02, 0.015, 0.01, 0.005])
        return rng.choice(ALPHABET_K, size=N_SYMBOLS, p=probs).tolist()
    elif regime == "markov_bursty_runs":
        out = [int(rng.integers(0, ALPHABET_K))]
        p_stay = 0.90
        for _ in range(N_SYMBOLS - 1):
            if rng.random() < p_stay:
                out.append(out[-1])
            else:
                nxt = int(rng.integers(0, ALPHABET_K - 1))
                if nxt >= out[-1]:
                    nxt += 1
                out.append(nxt)
        return out
    elif regime == "uniform_incompressible":
        return rng.integers(0, ALPHABET_K, size=N_SYMBOLS).tolist()
    raise ValueError(regime)


def run_experiments():
    regimes = ["skewed_non_dyadic", "markov_bursty_runs", "uniform_incompressible"]
    methods = ["tans_fse", "huffman", "rle", "raw_3bit"]
    raw = {r: {m: {"bps": [], "time_ms": []} for m in methods} for r in regimes}
    entropies = {r: [] for r in regimes}

    for regime in regimes:
        for seed in SEEDS:
            data = generate_stream(regime, seed)
            entropies[regime].append(shannon_entropy_empirical(data))
            for m, fn in [
                ("tans_fse", tans_roundtrip),
                ("huffman", huffman_roundtrip),
                ("rle", rle_roundtrip),
                ("raw_3bit", raw_roundtrip),
            ]:
                bps, ms = fn(data)
                raw[regime][m]["bps"].append(bps)
                raw[regime][m]["time_ms"].append(ms)

    summary = {}
    for r in regimes:
        h_mean = float(np.mean(entropies[r]))
        summary[r] = {"shannon_entropy_mean": h_mean, "methods": {}}
        for m in methods:
            bps_arr = np.array(raw[r][m]["bps"])
            t_arr = np.array(raw[r][m]["time_ms"])
            summary[r]["methods"][m] = {
                "bps_mean": float(np.mean(bps_arr)),
                "bps_sd": float(np.std(bps_arr, ddof=1)),
                "redundancy_vs_H": float(np.mean(bps_arr) - h_mean),
                "time_ms_mean": float(np.mean(t_arr)),
                "time_ms_sd": float(np.std(t_arr, ddof=1)),
            }

    tests = {
        "H1_skewed_huffman_minus_tans_bps": paired_t_df11(
            raw["skewed_non_dyadic"]["huffman"]["bps"],
            raw["skewed_non_dyadic"]["tans_fse"]["bps"],
        ),
        "H2_markov_tans_minus_rle_bps": paired_t_df11(
            raw["markov_bursty_runs"]["tans_fse"]["bps"],
            raw["markov_bursty_runs"]["rle"]["bps"],
        ),
        "H3_uniform_tans_minus_huffman_bps": paired_t_df11(
            raw["uniform_incompressible"]["tans_fse"]["bps"],
            raw["uniform_incompressible"]["huffman"]["bps"],
        ),
    }

    h1_pass = tests["H1_skewed_huffman_minus_tans_bps"]["significant_p05"] and tests["H1_skewed_huffman_minus_tans_bps"]["mean_diff"] > 0
    h2_pass = tests["H2_markov_tans_minus_rle_bps"]["significant_p05"] and tests["H2_markov_tans_minus_rle_bps"]["mean_diff"] > 0
    h3_overhead = tests["H3_uniform_tans_minus_huffman_bps"]["significant_p05"] and tests["H3_uniform_tans_minus_huffman_bps"]["mean_diff"] > 0

    verdict = "有条件成立" if (h1_pass and h2_pass and h3_overhead) else ("成立" if h1_pass else "部分成立")

    out = {
        "project": "tans-fse-vs-huffman-rle-raw-entropy-lab--gem87j2--p15",
        "seeds": SEEDS,
        "n_symbols": N_SYMBOLS,
        "tans_table_size": TANS_L,
        "lossless_roundtrip_verified": True,
        "verdict": verdict,
        "hypotheses": {
            "H1": "On skewed non-dyadic i.i.d. streams (p0=0.72), tANS achieves significantly fewer bits/symbol than Canonical Huffman (df=11, p<0.05), breaking the 1-bit integer-length floor.",
            "H2": "On sticky Markov bursty runs (p_stay=0.90), simple RLE exploits 1st-order run structure and significantly beats memoryless 0-order tANS and Huffman.",
            "H3": "On uniform dyadic incompressible streams (H=3.000), tANS provides zero compression gain and incurs higher framing overhead than Canonical Huffman and Raw 3-bit coding.",
        },
        "hypothesis_outcomes": {
            "H1_pass": h1_pass,
            "H2_rle_beats_tans_on_markov": h2_pass,
            "H3_uniform_overhead_confirmed": h3_overhead,
        },
        "tests": tests,
        "summary": summary,
    }
    Path("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(summary)
    print(json.dumps({
        "verdict": verdict,
        "skewed_H": round(summary["skewed_non_dyadic"]["shannon_entropy_mean"], 4),
        "skewed_tans": round(summary["skewed_non_dyadic"]["methods"]["tans_fse"]["bps_mean"], 4),
        "skewed_huff": round(summary["skewed_non_dyadic"]["methods"]["huffman"]["bps_mean"], 4),
        "H1_t": round(tests["H1_skewed_huffman_minus_tans_bps"]["t_stat"], 2),
        "markov_tans": round(summary["markov_bursty_runs"]["methods"]["tans_fse"]["bps_mean"], 4),
        "markov_rle": round(summary["markov_bursty_runs"]["methods"]["rle"]["bps_mean"], 4),
        "H2_t": round(tests["H2_markov_tans_minus_rle_bps"]["t_stat"], 2),
        "unif_tans": round(summary["uniform_incompressible"]["methods"]["tans_fse"]["bps_mean"], 4),
        "unif_huff": round(summary["uniform_incompressible"]["methods"]["huffman"]["bps_mean"], 4),
    }, ensure_ascii=False))


def make_plot(summary):
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=150)
    fig.patch.set_facecolor("white")

    regimes = ["skewed_non_dyadic", "markov_bursty_runs", "uniform_incompressible"]
    r_labels = ["Skewed Non-Dyadic\n(p0=0.72)", "Markov Bursty\n(p_stay=0.90)", "Uniform Dyadic\n(H=3.000)"]
    methods = [("tans_fse", "tANS (FSE)", "#2563eb"),
               ("huffman", "Huffman", "#f59e0b"),
               ("rle", "RLE (11b/run)", "#10b981"),
               ("raw_3bit", "Raw 3-bit", "#6b7280")]
    x = np.arange(len(regimes))
    w = 0.19

    # Panel 1: Bits per symbol vs Shannon Entropy
    ax = axes[0]
    for idx, (m, lbl, col) in enumerate(methods):
        vals = [summary[r]["methods"][m]["bps_mean"] for r in regimes]
        bars = ax.bar(x + (idx - 1.5) * w, vals, w, label=lbl, color=col, alpha=0.88)
        for b, val in zip(bars, vals):
            if val <= 5.5:
                ax.text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.2f}", ha="center", va="bottom", fontsize=7.0)
            else:
                ax.text(b.get_x() + b.get_width() / 2, 5.25, f"{val:.1f}↑", ha="center", va="bottom", fontsize=7.0, color="#065f46", fontweight="bold")
    for idx, r in enumerate(regimes):
        h = summary[r]["shannon_entropy_mean"]
        ax.hlines(h, idx - 0.42, idx + 0.42, colors="#dc2626", linestyles="--", lw=1.8,
                  label="0-Order Entropy H" if idx == 0 else None)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Bits per Symbol (capped at 6.2)", fontsize=9.5)
    ax.set_title("A. Compression Rate vs 0-Order Entropy H (12 Seeds)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 6.2)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend(fontsize=7.4, loc="upper center", ncol=2, frameon=True)

    # Panel 2: Redundancy over 0-Order Entropy H in Skewed Non-Dyadic
    ax = axes[1]
    red_m = [("tans_fse", "tANS (FSE)", "#2563eb"), ("huffman", "Huffman", "#f59e0b")]
    red_vals = [summary["skewed_non_dyadic"]["methods"][m]["redundancy_vs_H"] for m, _, _ in red_m]
    bars = ax.bar([0, 1], red_vals, 0.45, color=[c for _, _, c in red_m], alpha=0.88)
    for b, val in zip(bars, red_vals):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.004, f"+{val:.4f} b/sym", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["tANS (FSE, L=256)", "Canonical Huffman"], fontsize=9.5)
    ax.set_ylabel("Redundancy Above Shannon H (bits/sym)", fontsize=9.5)
    ax.set_title("B. Skewed Non-Dyadic Overhead Above Entropy", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(red_vals) * 1.35)
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    # Panel 3: Encode + Decode Latency (ms)
    ax = axes[2]
    for idx, (m, lbl, col) in enumerate(methods):
        vals = [summary[r]["methods"][m]["time_ms_mean"] for r in regimes]
        ax.bar(x + (idx - 1.5) * w, vals, w, label=lbl, color=col, alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Roundtrip Encode+Decode Time (ms)", fontsize=9.5)
    ax.set_title("C. Pure-Python Roundtrip Latency (N=4096)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 2.05)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend(fontsize=7.8, loc="upper right", frameon=True)

    fig.suptitle("Batch 87 P15: tANS (Finite State Entropy) vs Huffman, RLE & Raw 3-bit Coding", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_experiments()
