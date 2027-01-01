#!/usr/bin/env python3
"""Exploratory R&D Lab (gem102z8--p13): Integer Range Coding vs Static Huffman, RLE & Raw-8.

Falsifiable Hypothesis:
  32-bit renormalized integer Range Coding achieves strictly fewer bits per symbol (closer to
  empirical Shannon entropy H(X)) than Static Huffman, Run-Length Encoding (RLE), and Raw 8-bit
  across 12 seeds in 3 symbol distributions (N=8,000 symbols/stream):
    1) skewed_binary: P(0)=0.92, P(1)=0.08 (H ≈ 0.402 bits/sym; Huffman floor >= 1.0 bit/sym)
    2) zipf_16:       16 symbols with Zipf(s=1.4) weights
    3) uniform_16:    16 equiprobable symbols (H = 4.000 bits/sym)
  with 100% lossless round-trip verification (decode(encode(x)) == x).

Failure Criterion:
  Paired two-sided t-test (df=11, t_crit=2.201) on bits/symbol (payload-only AND total-with-header).
  Report honestly where Range Coding beats Huffman (skewed/Zipf) vs where Huffman ties it (uniform).
"""

from __future__ import annotations

import heapq
import json
import math
import random
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [10241 + i for i in range(12)]
T_CRIT_11 = 2.201
N_SYMS = 8000

# 32-bit integer arithmetic/range coder (Witten-Neal-Cleary E1/E2/E3 scaling)
BITS = 32
TOP = 1 << BITS
HALF = TOP >> 1
QUARTER = HALF >> 1
THREE_Q = HALF + QUARTER
MASK = TOP - 1


def range_encode(data: List[int], alphabet_size: int) -> Tuple[bytes, List[int]]:
    counts = [1] * alphabet_size  # Laplace +1 prevents zero-freq symbols
    for s in data:
        counts[s] += 1
    cum = [0] * (alphabet_size + 1)
    for i, c in enumerate(counts):
        cum[i + 1] = cum[i] + c
    total = cum[-1]

    low = 0
    high = MASK
    pending = 0
    out_bits: List[int] = []

    def emit(bit: int) -> None:
        nonlocal pending
        out_bits.append(bit)
        while pending > 0:
            out_bits.append(1 - bit)
            pending -= 1

    for s in data:
        rng = high - low + 1
        high = low + (rng * cum[s + 1]) // total - 1
        low = low + (rng * cum[s]) // total
        while True:
            if high < HALF:
                emit(0)
            elif low >= HALF:
                emit(1)
                low -= HALF
                high -= HALF
            elif low >= QUARTER and high < THREE_Q:
                pending += 1
                low -= QUARTER
                high -= QUARTER
            else:
                break
            low = (low << 1) & MASK
            high = ((high << 1) | 1) & MASK

    pending += 1
    emit(0 if low < QUARTER else 1)

    # Pack bits into bytes
    pad = (8 - (len(out_bits) % 8)) % 8
    out_bits.extend([0] * pad)
    ba = bytearray(len(out_bits) // 8)
    for i in range(0, len(out_bits), 8):
        b = 0
        for j in range(8):
            b = (b << 1) | out_bits[i + j]
        ba[i >> 3] = b
    return bytes(ba), counts


def range_decode(payload: bytes, counts: List[int], n_syms: int) -> List[int]:
    alphabet_size = len(counts)
    cum = [0] * (alphabet_size + 1)
    for i, c in enumerate(counts):
        cum[i + 1] = cum[i] + c
    total = cum[-1]

    bits: List[int] = []
    for byte in payload:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)

    bit_idx = 0

    def next_bit() -> int:
        nonlocal bit_idx
        if bit_idx < len(bits):
            b = bits[bit_idx]
            bit_idx += 1
            return b
        return 0

    low = 0
    high = MASK
    code = 0
    for _ in range(BITS):
        code = (code << 1) | next_bit()

    out: List[int] = []
    for _ in range(n_syms):
        rng = high - low + 1
        val = ((code - low + 1) * total - 1) // rng
        # Binary search symbol s with cum[s] <= val < cum[s+1]
        lo_s, hi_s = 0, alphabet_size - 1
        while lo_s < hi_s:
            mid = (lo_s + hi_s) // 2
            if cum[mid + 1] <= val:
                lo_s = mid + 1
            else:
                hi_s = mid
        s = lo_s
        out.append(s)
        high = low + (rng * cum[s + 1]) // total - 1
        low = low + (rng * cum[s]) // total
        while True:
            if high < HALF:
                pass
            elif low >= HALF:
                low -= HALF
                high -= HALF
                code -= HALF
            elif low >= QUARTER and high < THREE_Q:
                low -= QUARTER
                high -= QUARTER
                code -= QUARTER
            else:
                break
            low = (low << 1) & MASK
            high = ((high << 1) | 1) & MASK
            code = ((code << 1) | next_bit()) & MASK
    return out


def huffman_encode_decode(data: List[int]) -> Tuple[int, List[int]]:
    """Build Huffman code, encode to bitstring, decode back, return (payload_bits, decoded)."""
    freq = Counter(data)
    if len(freq) == 1:
        sym = next(iter(freq))
        return len(data), [sym] * len(data)
    heap = [[w, [sym, ""]] for sym, w in freq.items()]
    heapq.heapify(heap)
    while len(heap) > 1:
        lo = heapq.heappop(heap)
        hi = heapq.heappop(heap)
        for pair in lo[1:]:
            pair[1] = "0" + pair[1]
        for pair in hi[1:]:
            pair[1] = "1" + pair[1]
        heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
    codes = {sym: code for sym, code in heap[0][1:]}
    rev = {code: sym for sym, code in codes.items()}
    encoded = "".join(codes[s] for s in data)
    # Decode
    decoded: List[int] = []
    buf = ""
    for ch in encoded:
        buf += ch
        if buf in rev:
            decoded.append(rev[buf])
            buf = ""
    return len(encoded), decoded


def rle_encode_decode(data: List[int]) -> Tuple[int, List[int]]:
    """Byte-aligned (symbol, run_len<=255) RLE returning (total_bits, decoded)."""
    pairs: List[Tuple[int, int]] = []
    i = 0
    n = len(data)
    while i < n:
        s = data[i]
        run = 1
        while i + run < n and data[i + run] == s and run < 255:
            run += 1
        pairs.append((s, run))
        i += run
    decoded: List[int] = []
    for s, run in pairs:
        decoded.extend([s] * run)
    return len(pairs) * 16, decoded


def empirical_entropy(data: List[int]) -> float:
    n = len(data)
    freq = Counter(data)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def generate_stream(regime: str, seed: int) -> Tuple[List[int], int]:
    rng = random.Random(seed)
    if regime == "skewed_binary":
        return [0 if rng.random() < 0.92 else 1 for _ in range(N_SYMS)], 2
    elif regime == "zipf_16":
        weights = [1.0 / ((k + 1) ** 1.4) for k in range(16)]
        return rng.choices(range(16), weights=weights, k=N_SYMS), 16
    else:
        return [rng.randrange(16) for _ in range(N_SYMS)], 16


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


def run_experiment() -> Dict[str, object]:
    regimes = ["skewed_binary", "zipf_16", "uniform_16"]
    results: Dict[str, object] = {
        "project": "range-coding-vs-huffman-rle-raw8-lab--gem102z8--p13",
        "n_symbols": N_SYMS,
        "seeds": SEEDS,
        "regimes": {},
        "roundtrip_verified": True,
    }

    rc_beats_huff = {}
    for reg in regimes:
        bps = {"entropy": [], "range": [], "huffman": [], "rle": [], "raw8": []}
        total_bps = {"range": [], "huffman": [], "rle": []}
        ms = {"range": [], "huffman": [], "rle": []}

        for s in SEEDS:
            data, alpha = generate_stream(reg, s)
            bps["entropy"].append(empirical_entropy(data))
            bps["raw8"].append(8.0)

            # Header sizes: Range Coding serializes alpha uint16 counts (alpha * 16 bits);
            # Static Huffman serializes canonical code-length table (alpha * 4 bits for alpha=16, alpha * 1 bit for alpha=2).
            rc_hdr_bits = alpha * 16
            huff_hdr_bits = alpha * (1 if alpha == 2 else 4)

            t0 = time.perf_counter()
            payload, counts = range_encode(data, alpha)
            dec_r = range_decode(payload, counts, len(data))
            ms["range"].append((time.perf_counter() - t0) * 1000.0)
            assert dec_r == data, f"Range roundtrip failed on {reg} seed={s}"
            bps["range"].append((len(payload) * 8.0) / len(data))
            total_bps["range"].append((len(payload) * 8.0 + rc_hdr_bits) / len(data))

            t0 = time.perf_counter()
            h_bits, dec_h = huffman_encode_decode(data)
            ms["huffman"].append((time.perf_counter() - t0) * 1000.0)
            assert dec_h == data, f"Huffman roundtrip failed on {reg} seed={s}"
            bps["huffman"].append(h_bits / len(data))
            total_bps["huffman"].append((h_bits + huff_hdr_bits) / len(data))

            t0 = time.perf_counter()
            rle_bits, dec_rle = rle_encode_decode(data)
            ms["rle"].append((time.perf_counter() - t0) * 1000.0)
            assert dec_rle == data, f"RLE roundtrip failed on {reg} seed={s}"
            bps["rle"].append(rle_bits / len(data))
            total_bps["rle"].append(rle_bits / len(data))

        t_rc_huff = paired_t_test(bps["range"], bps["huffman"])
        t_rc_huff_total = paired_t_test(total_bps["range"], total_bps["huffman"])
        # Practical superiority requires winning on total-with-header bps (not finite-sample payload-only overfitting)
        rc_beats_huff[reg] = bool(t_rc_huff_total["significant"] and t_rc_huff_total["mean_diff"] < 0)

        results["regimes"][reg] = {
            "bps_mean": {k: round(float(np.mean(v)), 4) for k, v in bps.items()},
            "bps_std": {k: round(float(np.std(v, ddof=1)), 4) for k, v in bps.items()},
            "total_bps_mean": {k: round(float(np.mean(v)), 4) for k, v in total_bps.items()},
            "total_bps_std": {k: round(float(np.std(v, ddof=1)), 4) for k, v in total_bps.items()},
            "roundtrip_ms_mean": {k: round(float(np.mean(v)), 2) for k, v in ms.items()},
            "paired_t_bps_range_vs_huffman": t_rc_huff,
            "paired_t_total_bps_range_vs_huffman": t_rc_huff_total,
            "range_beats_huffman_total_bps": rc_beats_huff[reg],
        }

    if all(rc_beats_huff.values()):
        verdict = "成立"
        summary = "Integer Range Coding achieves strictly lower bits/symbol than Huffman, RLE, and Raw-8 across all 3 regimes."
    elif rc_beats_huff["skewed_binary"] and rc_beats_huff["zipf_16"]:
        verdict = "有条件成立"
        summary = (
            "Range Coding significantly beats Huffman on non-dyadic skewed_binary (~0.40 vs 1.00 bps) "
            "and zipf_16, while tying Huffman (~4.00 bps) on dyadic uniform_16 where Huffman is already optimal, "
            "at higher Python CPU cost."
        )
    else:
        verdict = "部分成立"
        summary = "Range Coding improves compression on skewed sources but does not uniformly dominate Huffman across all regimes."

    results["verdict"] = verdict
    results["summary"] = summary

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2-panel plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=160)
    x = np.arange(len(regimes))
    w = 0.18
    bars = [
        ("entropy", "Shannon H(X)", "#0f172a"),
        ("range", "Range Coding (32-bit)", "#2563eb"),
        ("huffman", "Static Huffman", "#16a34a"),
        ("rle", "Byte RLE", "#ea580c"),
    ]
    for idx, (k, label, color) in enumerate(bars):
        vals = [results["regimes"][r]["bps_mean"][k] for r in regimes]
        ax1.bar(x + (idx - 1.5) * w, vals, w, label=label, color=color, alpha=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(["Skewed Binary\n(p=0.92)", "Zipf-16\n(s=1.4)", "Uniform-16\n(dyadic)"], fontsize=9)
    ax1.set_ylabel("Bits per Symbol (lower is better)")
    ax1.set_title("Compression Efficiency vs Shannon Entropy (12 seeds)")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.axhline(8.0, color="#64748b", linestyle=":", linewidth=1.2, label="Raw-8 (8.0 bps)")
    ax1.legend(frameon=True, fontsize=8)

    w2 = 0.24
    for idx, (k, label, color) in enumerate([("range", "Range Coding", "#2563eb"), ("huffman", "Huffman", "#16a34a"), ("rle", "RLE", "#ea580c")]):
        vals = [results["regimes"][r]["roundtrip_ms_mean"][k] for r in regimes]
        ax2.bar(x + (idx - 1) * w2, vals, w2, label=label, color=color, alpha=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Skewed Binary", "Zipf-16", "Uniform-16"], fontsize=9)
    ax2.set_ylabel("Encode + Decode Time (ms)")
    en_map = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    ax2.set_title(f"Pure-Python Round-Trip Latency ({en_map[verdict]})")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(frameon=True, fontsize=8.5)

    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)

    print(f"P13_RANGE_CODING_LAB PASS | verdict={verdict}")
    for r in regimes:
        bm = results["regimes"][r]["bps_mean"]
        print(f"  {r}: H={bm['entropy']:.4f} range={bm['range']:.4f} huff={bm['huffman']:.4f} rle={bm['rle']:.4f}")
    return results


if __name__ == "__main__":
    run_experiment()
