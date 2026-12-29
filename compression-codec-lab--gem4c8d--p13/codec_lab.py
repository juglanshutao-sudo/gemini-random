#!/usr/bin/env python3
"""
Lossless Compression Codec Lab (Batch 3 P13 - Exploratory R&D)
From-scratch implementations of Huffman, LZ77, LZW, and Move-to-Front+Huffman
verified 100% lossless across 4 distinct corpora, comparing empirical bits/byte
against Shannon 0th-order entropy H0.
"""
import argparse
import heapq
import json
import math
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def shannon_h0(data: bytes) -> float:
    if not data:
        return 0.0
    n = len(data)
    counts = Counter(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


# --- 1. Canonical Huffman ---
def huffman_encode(data: bytes) -> Tuple[bytes, Dict[int, str], int]:
    if not data:
        return b"", {}, 0
    counts = Counter(data)
    if len(counts) == 1:
        sym = next(iter(counts))
        codes = {sym: "0"}
    else:
        heap = [[w, [sym, ""]] for sym, w in counts.items()]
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
    bitstr = "".join(codes[b] for b in data)
    pad = (8 - len(bitstr) % 8) % 8
    bitstr_padded = bitstr + ("0" * pad)
    out = bytes(int(bitstr_padded[i : i + 8], 2) for i in range(0, len(bitstr_padded), 8))
    # Header overhead: ~2 bytes per distinct symbol
    return out, codes, len(out) + len(codes) * 2


def huffman_decode(encoded: bytes, codes: Dict[int, str], orig_len: int) -> bytes:
    if orig_len == 0:
        return b""
    rev = {v: k for k, v in codes.items()}
    bits = "".join(f"{b:08b}" for b in encoded)
    out = bytearray()
    cur = ""
    for ch in bits:
        cur += ch
        if cur in rev:
            out.append(rev[cur])
            cur = ""
            if len(out) == orig_len:
                break
    return bytes(out)


# --- 2. LZ77 (sliding window) ---
def lz77_encode(data: bytes, window: int = 255, max_len: int = 18) -> Tuple[List[Tuple[int, int, int]], int]:
    tokens: List[Tuple[int, int, int]] = []
    i, n = 0, len(data)
    while i < n:
        best_dist, best_len = 0, 0
        start = max(0, i - window)
        for j in range(start, i):
            l = 0
            while l < max_len and i + l < n - 1 and data[j + l] == data[i + l]:
                l += 1
            if l > best_len:
                best_len = l
                best_dist = i - j
        if best_len >= 3:
            nxt = data[i + best_len]
            tokens.append((best_dist, best_len, nxt))
            i += best_len + 1
        else:
            tokens.append((0, 0, data[i]))
            i += 1
    # Compact bit-cost: literal=(1 bit flag + 8 bits)=9 bits; match=(1+8+5+8)=22 bits
    total_bits = sum(9 if d == 0 else 22 for d, _, _ in tokens)
    return tokens, (total_bits + 7) // 8


def lz77_decode(tokens: List[Tuple[int, int, int]]) -> bytes:
    out = bytearray()
    for dist, length, nxt in tokens:
        if dist > 0:
            for _ in range(length):
                out.append(out[-dist])
        out.append(nxt)
    return bytes(out)


# --- 3. LZW (12-bit dictionary) ---
def lzw_encode(data: bytes, max_dict: int = 4096) -> Tuple[List[int], int]:
    if not data:
        return [], 0
    dictionary = {bytes([i]): i for i in range(256)}
    next_code = 256
    w = bytes([data[0]])
    codes: List[int] = []
    for b in data[1:]:
        wc = w + bytes([b])
        if wc in dictionary:
            w = wc
        else:
            codes.append(dictionary[w])
            if next_code < max_dict:
                dictionary[wc] = next_code
                next_code += 1
            w = bytes([b])
    codes.append(dictionary[w])
    # 12 bits per LZW code
    return codes, (len(codes) * 12 + 7) // 8


def lzw_decode(codes: List[int], max_dict: int = 4096) -> bytes:
    if not codes:
        return b""
    dictionary = {i: bytes([i]) for i in range(256)}
    next_code = 256
    w = dictionary[codes[0]]
    out = bytearray(w)
    for k in codes[1:]:
        if k in dictionary:
            entry = dictionary[k]
        elif k == next_code:
            entry = w + w[:1]
        else:
            raise ValueError(f"Bad LZW code {k}")
        out.extend(entry)
        if next_code < max_dict:
            dictionary[next_code] = w + entry[:1]
            next_code += 1
        w = entry
    return bytes(out)


# --- 4. MTF + Huffman ---
def mtf_encode(data: bytes) -> bytes:
    alphabet = list(range(256))
    out = bytearray()
    for b in data:
        idx = alphabet.index(b)
        out.append(idx)
        if idx > 0:
            alphabet.pop(idx)
            alphabet.insert(0, b)
    return bytes(out)


def mtf_decode(data: bytes) -> bytes:
    alphabet = list(range(256))
    out = bytearray()
    for idx in data:
        b = alphabet[idx]
        out.append(b)
        if idx > 0:
            alphabet.pop(idx)
            alphabet.insert(0, b)
    return bytes(out)


def build_corpora() -> Dict[str, bytes]:
    rng = np.random.default_rng(42)
    prose = (
        b"the quick brown fox jumps over the lazy dog in the quiet autonomous research lab. "
        b"repeatable experiments require baselines, seeds, and falsifiable hypotheses. "
    ) * 32
    json_logs = b"\n".join(
        f'{{"ts":"2026-12-30T03:{i%60:02d}:00Z","lvl":"INFO","svc":"worker-{i%4}","ok":true,"ms":{12 + (i%9)}}}'.encode()
        for i in range(60)
    )
    dna_motifs = [b"ACGTACGT", b"TTTTAAAA", b"GCGCGCGC", b"ATGCTAGC"]
    dna = b"".join(dna_motifs[int(i)] for i in rng.integers(0, 4, size=600))
    rand_bin = bytes(rng.integers(0, 256, size=4096, dtype=np.uint8).tolist())
    return {"prose": prose, "json_logs": json_logs, "dna_repeats": dna, "random_binary": rand_bin}


def run_benchmark() -> Dict:
    corpora = build_corpora()
    res = {"corpora": {}}
    all_lossless = True

    for name, raw in corpora.items():
        h0 = shannon_h0(raw)
        n = len(raw)

        # Huffman
        h_enc, h_codes, h_bytes = huffman_encode(raw)
        if huffman_decode(h_enc, h_codes, n) != raw:
            all_lossless = False

        # LZ77
        lz_toks, lz_bytes = lz77_encode(raw)
        if lz77_decode(lz_toks) != raw:
            all_lossless = False

        # LZW
        lzw_codes, lzw_bytes = lzw_encode(raw)
        if lzw_decode(lzw_codes) != raw:
            all_lossless = False

        # MTF + Huffman
        mtf = mtf_encode(raw)
        mh_enc, mh_codes, mh_bytes = huffman_encode(mtf)
        if mtf_decode(huffman_decode(mh_enc, mh_codes, n)) != raw:
            all_lossless = False

        res["corpora"][name] = {
            "raw_bytes": n,
            "shannon_h0_bpb": round(h0, 3),
            "Huffman_bpb": round(h_bytes * 8.0 / n, 3),
            "LZ77_bpb": round(lz_bytes * 8.0 / n, 3),
            "LZW_bpb": round(lzw_bytes * 8.0 / n, 3),
            "MTF_Huffman_bpb": round(mh_bytes * 8.0 / n, 3),
        }

    # Hypothesis check: dictionary codecs (LZ77/LZW) beat Shannon H0 on structured/repetitive corpora,
    # while ALL codecs exceed H0 on incompressible random_binary (Shannon source coding theorem).
    j = res["corpora"]["json_logs"]
    d = res["corpora"]["dna_repeats"]
    r = res["corpora"]["random_binary"]
    res["hypothesis_check"] = {
        "all_codecs_100pct_lossless": all_lossless,
        "lzw_beats_h0_on_json_logs": j["LZW_bpb"] < j["shannon_h0_bpb"],
        "lzw_beats_h0_on_dna": d["LZW_bpb"] < d["shannon_h0_bpb"],
        "no_codec_beats_h0_on_random_binary": min(r["Huffman_bpb"], r["LZ77_bpb"], r["LZW_bpb"], r["MTF_Huffman_bpb"]) >= r["shannon_h0_bpb"],
    }
    return res


def plot_benchmark(results: Dict, out_path: Path) -> None:
    corpora = list(results["corpora"].keys())
    labels = ["English Prose", "JSON Logs", "DNA Repeats", "Random Binary"]
    metrics = [("shannon_h0_bpb", "Shannon H0", "#0f172a"), ("Huffman_bpb", "Huffman", "#64748b"), ("LZ77_bpb", "LZ77", "#2563eb"), ("LZW_bpb", "LZW", "#059669"), ("MTF_Huffman_bpb", "MTF+Huff", "#d97706")]

    fig, ax = plt.subplots(figsize=(11.5, 4.8), dpi=150)
    x = np.arange(len(corpora))
    w = 0.15
    for idx, (key, lbl, col) in enumerate(metrics):
        vals = [results["corpora"][c][key] for c in corpora]
        ax.bar(x + (idx - 2) * w, vals, w, label=lbl, color=col)
    ax.axhline(8.0, color="#ef4444", linestyle="--", linewidth=1.1, label="Uncompressed (8.0 bpb)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Compressed Size (Bits per Byte, Lower is Better)")
    ax.set_title("From-Scratch Lossless Codecs vs. Shannon 0th-Order Entropy H0", fontsize=12, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(ncol=3, fontsize=8.5)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Lossless Compression Codec Benchmark")
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_benchmark()
    plot_benchmark(res, out_dir / "codec_benchmark.png")
    (out_dir / "summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
