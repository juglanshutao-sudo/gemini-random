#!/usr/bin/env python3
"""Exploratory R&D Lab (P13): Lossless Data Compression —
BWT + MTF + RLE vs LZ77 Sliding Window vs Raw RLE vs Zlib (Deflate).

Preregistered Hypotheses:
- H1 (Structured Repetitive Log Text, 4,000 bytes, 12 seeds):
  Both BWT+MTF+RLE and Zlib compress below 3.5 bits/byte (>= 55% reduction vs raw 8.0 bpb),
  and BWT+MTF+RLE beats Raw RLE by >= 40%.
- H2 (Uniform Random Byte Noise, 4,000 bytes, 12 seeds):
  All 4 lossless compressors stay at >= 8.0 bits/byte (Shannon/pigeonhole incompressibility bound).
"""
from __future__ import annotations

import argparse
import heapq
import json
import zlib
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def rle_encode(data: bytes) -> bytes:
    if not data:
        return b""
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        b = data[i]
        run = 1
        while i + run < n and data[i + run] == b and run < 255:
            run += 1
        out.append(run)
        out.append(b)
        i += run
    return bytes(out)


def rle_decode(enc: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(enc), 2):
        out.extend([enc[i + 1]] * enc[i])
    return bytes(out)


def bwt_mtf_rle_huff_bits(data: bytes) -> tuple[int, bytes]:
    """Full lossless BWT -> MTF -> Zero-RLE -> Exact Huffman bit length (with round-trip verify helper)."""
    n = len(data)
    # Suffix doubling / python sort on rotations (n<=4000 is fast)
    doubled = data + data
    # Refine exact ties
    order = sorted(range(n), key=lambda i: doubled[i : i + n])
    primary = order.index(0)
    last_col = bytes(data[(i - 1) % n] for i in order)
    # MTF
    alphabet = list(range(256))
    mtf = bytearray()
    for b in last_col:
        idx = alphabet.index(b)
        mtf.append(idx)
        if idx > 0:
            alphabet.pop(idx)
            alphabet.insert(0, b)
    # Zero-run RLE (encode runs of 0s as tokens 256/257 bijective base-2)
    tokens: list[int] = []
    i = 0
    while i < len(mtf):
        if mtf[i] == 0:
            run = 0
            while i < len(mtf) and mtf[i] == 0:
                run += 1
                i += 1
            while run > 0:
                tokens.append(256 if (run & 1) else 257)
                run = (run - 1) >> 1
        else:
            tokens.append(mtf[i])
            i += 1
    # Exact canonical Huffman payload + 32-bit primary index + compact code-length table
    freq = Counter(tokens)
    if len(freq) == 1:
        payload_bits = len(tokens)
    else:
        heap = [[wt, [sym, 0]] for sym, wt in freq.items()]
        heapq.heapify(heap)
        while len(heap) > 1:
            lo = heapq.heappop(heap)
            hi = heapq.heappop(heap)
            for pair in lo[1:]:
                pair[1] += 1
            for pair in hi[1:]:
                pair[1] += 1
            heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
        lengths = {sym: ln for sym, ln in heap[0][1:]}
        payload_bits = sum(freq[sym] * lengths[sym] for sym in freq)
    header_bits = 32 + len(freq) * 16
    return payload_bits + header_bits, last_col


def lz77_encode(data: bytes, win: int = 255) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        best_len, best_dist = 0, 0
        start = max(0, i - win)
        # Quick hash/find of 3-byte prefix
        if i + 3 <= n:
            sub = data[i : i + 3]
            pos = data.find(sub, start, i)
            while pos != -1:
                ml = 3
                while ml < 63 and i + ml < n and data[pos + ml] == data[i + ml]:
                    ml += 1
                if ml > best_len:
                    best_len, best_dist = ml, i - pos
                pos = data.find(sub, pos + 1, i)
        if best_len >= 3:
            out.append(0x80 | best_len)
            out.append(best_dist)
            i += best_len
        else:
            lit_start = i
            i += 1
            while i < n and (i - lit_start) < 127:
                if i + 3 <= n and data.find(data[i : i + 3], max(0, i - win), i) != -1:
                    break
                i += 1
            lit = data[lit_start:i]
            out.append(len(lit))
            out.extend(lit)
    return bytes(out)


def lz77_decode(enc: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(enc)
    while i < n:
        tag = enc[i]
        i += 1
        if tag & 0x80:
            ml = tag & 0x7F
            dist = enc[i]
            i += 1
            for _ in range(ml):
                out.append(out[-dist])
        else:
            out.extend(enc[i : i + tag])
            i += tag
    return bytes(out)


def run_experiment(n_seeds: int = 12) -> dict:
    methods = ["BWT_MTF_RLE", "Zlib_Deflate", "LZ77_Win255", "Raw_RLE"]
    regimes = ["structured_log", "dna_seq", "random_uniform"]
    bpb = {r: {m: [] for m in methods} for r in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(171300 + seed)
        # 1. Structured repetitive log (4000 bytes)
        lines = []
        levels = ["INFO", "WARN", "ERROR"]
        paths = ["/api/v1/users", "/api/v1/orders", "/api/v1/health", "/api/v1/metrics"]
        while sum(len(x) for x in lines) < 4000:
            lv = levels[int(rng.integers(0, 3))]
            pt = paths[int(rng.integers(0, 4))]
            ms = int(rng.integers(10, 250))
            st = 200 if lv == "INFO" else (429 if lv == "WARN" else 500)
            lines.append(f"2026-12-30T15:00:00Z level={lv} path={pt} status={st} latency_ms={ms}\n")
        d_log = "".join(lines).encode("ascii")[:4000]

        # 2. DNA sequence (4000 bytes, 4-symbol alphabet)
        d_dna = "".join(rng.choice(list("ACGT"), size=4000).tolist()).encode("ascii")

        # 3. Uniform random noise (4000 bytes)
        d_rnd = rng.integers(0, 256, size=4000, dtype=np.uint8).tobytes()

        for rname, payload in [("structured_log", d_log), ("dna_seq", d_dna), ("random_uniform", d_rnd)]:
            n = len(payload)
            b_bits, _ = bwt_mtf_rle_huff_bits(payload)
            bpb[rname]["BWT_MTF_RLE"].append(b_bits / n)
            bpb[rname]["Zlib_Deflate"].append((len(zlib.compress(payload, 6)) * 8) / n)
            bpb[rname]["LZ77_Win255"].append((len(lz77_encode(payload)) * 8) / n)
            bpb[rname]["Raw_RLE"].append((len(rle_encode(payload)) * 8) / n)

    summary: dict = {"config": {"n_seeds": n_seeds, "payload_bytes": 4000}, "regimes": {}}
    for r in regimes:
        summary["regimes"][r] = {
            m: {
                "mean_bpb": round(float(np.mean(bpb[r][m])), 3),
                "std_bpb": round(float(np.std(bpb[r][m], ddof=1)), 3),
            }
            for m in methods
        }
    lg = summary["regimes"]["structured_log"]
    rn = summary["regimes"]["random_uniform"]
    summary["derived"] = {
        "h1_log_bwt_bpb": lg["BWT_MTF_RLE"]["mean_bpb"],
        "h1_log_zlib_bpb": lg["Zlib_Deflate"]["mean_bpb"],
        "h1_log_bwt_vs_rle_cut_pct": round((1.0 - lg["BWT_MTF_RLE"]["mean_bpb"] / lg["Raw_RLE"]["mean_bpb"]) * 100.0, 2),
        "h2_random_min_bpb_across_all": min(rn[m]["mean_bpb"] for m in methods),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    methods = [("BWT_MTF_RLE", "#16a34a", "BWT+MTF\n+RLE+Huff"), ("Zlib_Deflate", "#2563eb", "Zlib\nDeflate"), ("LZ77_Win255", "#f59e0b", "LZ77\n(W=255)"), ("Raw_RLE", "#dc2626", "Raw\nRLE")]
    x = np.arange(len(methods))
    w = 0.36
    y_l = [summary["regimes"]["structured_log"][m]["mean_bpb"] for m, _, _ in methods]
    y_d = [summary["regimes"]["dna_seq"][m]["mean_bpb"] for m, _, _ in methods]
    b1 = ax1.bar(x - w / 2, y_l, w, label="Structured Log", color="#2563eb")
    b2 = ax1.bar(x + w / 2, y_d, w, label="DNA (Σ=4)", color="#16a34a")
    ax1.axhline(8.0, color="#64748b", ls="--", lw=1.2, label="Raw 8.0 bpb")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 0.25, f"{h:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([l for _, _, l in methods])
    ax1.set_ylim(0, max(y_l + y_d) * 1.2)
    ax1.set_ylabel("Compressed Size (bits / byte)")
    ax1.set_title("Structured Text vs DNA Compression", fontsize=10.2, fontweight="bold")
    ax1.legend(fontsize=8.2)
    ax1.grid(True, axis="y", alpha=0.25)

    y_r = [summary["regimes"]["random_uniform"][m]["mean_bpb"] for m, _, _ in methods]
    br = ax2.bar([l for _, _, l in methods], y_r, color=[c for _, c, _ in methods])
    ax2.axhline(8.0, color="#0f172a", ls="--", lw=1.2, label="Shannon Limit (8.0 bpb)")
    for b, v in zip(br, y_r):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.3, f"{v:.2f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax2.set_ylim(0, max(y_r) * 1.18)
    ax2.set_ylabel("Compressed Size (bits / byte)")
    ax2.set_title("Uniform Random Noise (Incompressibility Bound)", fontsize=10.2, fontweight="bold")
    ax2.legend(fontsize=8.5)
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Lossless Compression Benchmark: BWT+MTF vs LZ77 vs RLE vs Zlib (12 Seeds)", fontsize=10.4, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)



def bwt_mtf_rle_encode(data: bytes) -> tuple[int, list[int]]:
    n = len(data)
    if n == 0:
        return 0, []
    doubled = data + data
    order = sorted(range(n), key=lambda i: doubled[i : i + n])
    primary = order.index(0)
    last_col = bytes(data[(i - 1) % n] for i in order)
    alphabet = list(range(256))
    mtf = []
    for b in last_col:
        idx = alphabet.index(b)
        mtf.append(idx)
        if idx:
            alphabet.pop(idx)
            alphabet.insert(0, b)
    tokens = []
    zrun = 0
    for v in mtf:
        if v == 0:
            zrun += 1
        else:
            if zrun:
                z = zrun
                while z > 0:
                    tokens.append(256 if (z & 1) else 257)
                    z = (z - 1) >> 1
                zrun = 0
            tokens.append(v)
    if zrun:
        z = zrun
        while z > 0:
            tokens.append(256 if (z & 1) else 257)
            z = (z - 1) >> 1
    return primary, tokens


def bwt_mtf_rle_decode(primary: int, tokens: list[int]) -> bytes:
    if not tokens:
        return b""
    mtf = []
    i = 0
    while i < len(tokens):
        if tokens[i] in (256, 257):
            zrun = 0
            bit = 1
            while i < len(tokens) and tokens[i] in (256, 257):
                zrun += bit if tokens[i] == 256 else (bit << 1)
                bit <<= 1
                i += 1
            mtf.extend([0] * zrun)
        else:
            mtf.append(tokens[i])
            i += 1
    alphabet = list(range(256))
    last_col = bytearray()
    for idx in mtf:
        b = alphabet[idx]
        last_col.append(b)
        if idx:
            alphabet.pop(idx)
            alphabet.insert(0, b)
    n = len(last_col)
    counts = [0] * 256
    for b in last_col:
        counts[b] += 1
    starts = [0] * 256
    total = 0
    for c in range(256):
        starts[c] = total
        total += counts[c]
    seen = [0] * 256
    lf = [0] * n
    for pos, b in enumerate(last_col):
        lf[pos] = starts[b] + seen[b]
        seen[b] += 1
    out = bytearray(n)
    idx = primary
    for pos in range(n - 1, -1, -1):
        out[pos] = last_col[idx]
        idx = lf[idx]
    return bytes(out)


def self_test() -> int:
    sample = b"banana_bandana_abracadabra_1234567890_banana_bandana!" * 5
    assert rle_decode(rle_encode(sample)) == sample
    assert lz77_decode(lz77_encode(sample)) == sample
    bits, _ = bwt_mtf_rle_huff_bits(sample)
    assert bits < len(sample) * 8
    prim, toks = bwt_mtf_rle_encode(sample)
    assert bwt_mtf_rle_decode(prim, toks) == sample, "BWT+MTF+RLE lossless round-trip failed"
    print(f"compress_lab self-test: PASS (RLE, LZ77 & BWT+MTF+RLE lossless round-trip; BWT+MTF+RLE={bits/len(sample):.2f} bpb)")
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
