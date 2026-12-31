#!/usr/bin/env python3
"""P11 Exploratory R&D: LZSS Sliding-Window Compression vs LZW, Canonical Huffman & RLE.

Falsifiable Hypothesis:
  On structured text/log streams (Regime 1: JSON/log templates) and mixed binary-text
  streams (Regime 2: periodic telemetry), LZSS (4096-byte window, min match 3) achieves
  a statistically significantly lower compression ratio (compressed_bytes / raw_bytes,
  paired t-test df=11, |t| > 2.201) than LZW (12-bit), Canonical Huffman (order-0), and RLE,
  while on high-entropy / low-repetition symbol streams (Regime 3: skewed unigram i.i.d.
  bytes), order-0 Canonical Huffman outperforms LZSS.

All 4 codecs are strictly lossless and round-trip verified on every seed and regime.
"""
from __future__ import annotations

import heapq
import json
import math
import random
import struct
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))
T_CRIT = 2.201


# --- 1. LZSS (12-bit offset up to 4095, 4-bit length 3..18, flag-byte framing) ---
def lzss_compress(data: bytes, window: int = 4096, max_len: int = 18) -> bytes:
    n = len(data)
    out = bytearray(struct.pack("<I", n))
    i = 0
    # Hash chain for fast matching on 3-byte prefixes
    heads: Dict[bytes, List[int]] = {}
    while i < n:
        flag = 0
        chunk = bytearray()
        for bit in range(8):
            if i >= n:
                break
            best_len = 0
            best_dist = 0
            if i + 3 <= n:
                key = data[i:i + 3]
                cands = heads.get(key)
                if cands:
                    # Check up to 24 most recent candidates inside window
                    for pos in reversed(cands[-24:]):
                        dist = i - pos
                        if dist > window:
                            break
                        mlen = 3
                        lim = min(max_len, n - i)
                        while mlen < lim and data[pos + mlen] == data[i + mlen]:
                            mlen += 1
                        if mlen > best_len:
                            best_len = mlen
                            best_dist = dist
                            if best_len == lim:
                                break
            if best_len >= 3:
                flag |= (1 << bit)
                # Pack 12-bit dist (1..4095) and 4-bit (len-3) (0..15)
                token = ((best_dist - 1) << 4) | (best_len - 3)
                chunk.extend(struct.pack("<H", token))
                for k in range(best_len):
                    if i + k + 3 <= n:
                        heads.setdefault(data[i + k:i + k + 3], []).append(i + k)
                i += best_len
            else:
                chunk.append(data[i])
                if i + 3 <= n:
                    heads.setdefault(data[i:i + 3], []).append(i)
                i += 1
        out.append(flag)
        out.extend(chunk)
    return bytes(out)


def lzss_decompress(blob: bytes) -> bytes:
    orig_len = struct.unpack("<I", blob[:4])[0]
    out = bytearray()
    idx = 4
    blen = len(blob)
    while len(out) < orig_len and idx < blen:
        flag = blob[idx]
        idx += 1
        for bit in range(8):
            if len(out) >= orig_len or idx >= blen:
                break
            if (flag >> bit) & 1:
                token = struct.unpack("<H", blob[idx:idx + 2])[0]
                idx += 2
                dist = (token >> 4) + 1
                length = (token & 0xF) + 3
                start = len(out) - dist
                for k in range(length):
                    out.append(out[start + k])
            else:
                out.append(blob[idx])
                idx += 1
    return bytes(out)


# --- 2. LZW (12-bit fixed-width codes, dictionary reset at 4096) ---
def lzw_compress(data: bytes) -> bytes:
    if not data:
        return b""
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
            if next_code < 4096:
                dictionary[wc] = next_code
                next_code += 1
            else:
                dictionary = {bytes([i]): i for i in range(256)}
                next_code = 256
            w = bytes([b])
    codes.append(dictionary[w])
    # Pack 12-bit codes tightly
    out = bytearray(struct.pack("<I", len(codes)))
    buf = 0
    bits = 0
    for c in codes:
        buf = (buf << 12) | c
        bits += 12
        while bits >= 8:
            bits -= 8
            out.append((buf >> bits) & 0xFF)
    if bits > 0:
        out.append((buf << (8 - bits)) & 0xFF)
    return bytes(out)


def lzw_decompress(blob: bytes) -> bytes:
    if not blob:
        return b""
    num_codes = struct.unpack("<I", blob[:4])[0]
    codes: List[int] = []
    buf = 0
    bits = 0
    for byte in blob[4:]:
        buf = (buf << 8) | byte
        bits += 8
        while bits >= 12 and len(codes) < num_codes:
            bits -= 12
            codes.append((buf >> bits) & 0xFFF)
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
        if next_code < 4096:
            dictionary[next_code] = w + entry[:1]
            next_code += 1
        else:
            dictionary = {i: bytes([i]) for i in range(256)}
            next_code = 256
        w = entry
    return bytes(out)


# --- 3. Canonical Huffman (order-0 byte coding with compact frequency header) ---
def huffman_compress(data: bytes) -> bytes:
    n = len(data)
    if n == 0:
        return struct.pack("<IH", 0, 0)
    counts = Counter(data)
    if len(counts) == 1:
        sym = next(iter(counts))
        return struct.pack("<IHB", n, 1, sym)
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
    lengths = sorted([(len(code), sym) for sym, code in heap[0][1:]])
    # Canonical code assignment
    codes: Dict[int, Tuple[int, int]] = {}
    code_val = 0
    prev_len = 0
    for clen, sym in lengths:
        code_val <<= (clen - prev_len)
        codes[sym] = (code_val, clen)
        code_val += 1
        prev_len = clen
    # Header: orig_len (4B), num_syms (2B), then (sym 1B, code_len 1B) pairs
    out = bytearray(struct.pack("<IH", n, len(lengths)))
    for clen, sym in lengths:
        out.append(sym)
        out.append(clen)
    buf = 0
    bits = 0
    for b in data:
        cv, cl = codes[b]
        buf = (buf << cl) | cv
        bits += cl
        while bits >= 8:
            bits -= 8
            out.append((buf >> bits) & 0xFF)
    if bits > 0:
        out.append((buf << (8 - bits)) & 0xFF)
    return bytes(out)


def huffman_decompress(blob: bytes) -> bytes:
    orig_len, num_syms = struct.unpack("<IH", blob[:6])
    if orig_len == 0:
        return b""
    if num_syms == 1:
        return bytes([blob[6]]) * orig_len
    pos = 6
    lengths = []
    for _ in range(num_syms):
        lengths.append((blob[pos + 1], blob[pos]))
        pos += 2
    lengths.sort()
    decode_map: Dict[Tuple[int, int], int] = {}
    code_val = 0
    prev_len = 0
    for clen, sym in lengths:
        code_val <<= (clen - prev_len)
        decode_map[(clen, code_val)] = sym
        code_val += 1
        prev_len = clen
    out = bytearray()
    cur = 0
    clen = 0
    for byte in blob[pos:]:
        for shift in range(7, -1, -1):
            cur = (cur << 1) | ((byte >> shift) & 1)
            clen += 1
            sym = decode_map.get((clen, cur))
            if sym is not None:
                out.append(sym)
                cur = 0
                clen = 0
                if len(out) == orig_len:
                    return bytes(out)
    return bytes(out)


# --- 4. PackBits-style RLE ---
def rle_compress(data: bytes) -> bytes:
    n = len(data)
    out = bytearray()
    i = 0
    while i < n:
        run = 1
        while i + run < n and data[i + run] == data[i] and run < 128:
            run += 1
        if run >= 3:
            out.append(0x80 | (run - 1))
            out.append(data[i])
            i += run
        else:
            lit_start = i
            lit_len = 0
            while i < n and lit_len < 128:
                if i + 2 < n and data[i] == data[i + 1] == data[i + 2]:
                    break
                i += 1
                lit_len += 1
            out.append(lit_len - 1)
            out.extend(data[lit_start:lit_start + lit_len])
    return bytes(out)


def rle_decompress(blob: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(blob)
    while i < n:
        hdr = blob[i]
        i += 1
        if hdr & 0x80:
            cnt = (hdr & 0x7F) + 1
            out.extend([blob[i]] * cnt)
            i += 1
        else:
            cnt = hdr + 1
            out.extend(blob[i:i + cnt])
            i += cnt
    return bytes(out)


# --- 3 Regimes (8 KB streams per seed) ---
def gen_regime_data(regime: str, seed: int) -> bytes:
    rng = random.Random(seed)
    if regime == "structured_logs":
        endpoints = ["/api/v2/orders", "/api/v2/inventory", "/api/v2/auth/token", "/api/v2/metrics"]
        statuses = ["200 OK", "201 CREATED", "304 NOT_MODIFIED", "429 RATE_LIMIT"]
        lines = []
        for idx in range(110):
            ep = endpoints[rng.randrange(len(endpoints))]
            st = statuses[rng.randrange(len(statuses))]
            ms = rng.randint(4, 180)
            lines.append(f'{{"ts":"2026-12-31T10:{idx%60:02d}:00Z","svc":"gateway","ep":"{ep}","status":"{st}","ms":{ms}}}\n')
        return "".join(lines).encode("utf-8")[:8192]
    elif regime == "sparse_telemetry":
        # Runs of zeros interspersed with repeated sensor frames
        out = bytearray()
        frame_templates = [bytes([rng.randint(10, 60) for _ in range(16)]) for _ in range(6)]
        while len(out) < 8192:
            if rng.random() < 0.45:
                out.extend(b"\x00" * rng.randint(12, 64))
            else:
                tpl = bytearray(frame_templates[rng.randrange(len(frame_templates))])
                tpl[rng.randrange(16)] = rng.randint(0, 255)
                out.extend(tpl)
        return bytes(out[:8192])
    elif regime == "skewed_iid_bytes":
        # Order-0 Zipf/geometric skewed independent bytes (no multi-byte phrase repeats)
        alphabet = list(range(32))
        weights = [1.0 / ((k + 1) ** 1.45) for k in range(32)]
        return bytes(rng.choices(alphabet, weights=weights, k=8192))
    raise ValueError(regime)


def paired_t(a: List[float], b: List[float]) -> Tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / len(diffs)
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (len(diffs) - 1)
    se = math.sqrt(var_d / len(diffs)) if var_d > 0 else 1e-12
    return mean_d, mean_d / se


def main() -> None:
    codecs = {
        "LZSS": (lzss_compress, lzss_decompress),
        "LZW-12": (lzw_compress, lzw_decompress),
        "Huffman": (huffman_compress, huffman_decompress),
        "RLE": (rle_compress, rle_decompress),
    }
    regimes = ["structured_logs", "sparse_telemetry", "skewed_iid_bytes"]
    results: Dict[str, Dict] = {}

    for reg in regimes:
        ratios: Dict[str, List[float]] = {k: [] for k in codecs}
        for seed in SEEDS:
            raw = gen_regime_data(reg, seed * 31 + regimes.index(reg) * 7)
            for name, (enc, dec) in codecs.items():
                comp = enc(raw)
                dec_out = dec(comp)
                assert dec_out == raw, f"Lossless round-trip failed for {name} on {reg} seed={seed}"
                ratios[name].append(len(comp) / len(raw))
        summary = {}
        for name, vals in ratios.items():
            m = float(np.mean(vals))
            s = float(np.std(vals, ddof=1))
            summary[name] = {"mean": round(m, 5), "std": round(s, 5)}
        tests = {}
        for base in ("LZW-12", "Huffman", "RLE"):
            md, tval = paired_t(ratios["LZSS"], ratios[base])
            tests[f"LZSS_vs_{base}"] = {
                "mean_diff": round(md, 5),
                "t_stat": round(tval, 3),
                "sig_005": abs(tval) > T_CRIT,
            }
        results[reg] = {"summary": summary, "paired_t_df11": tests}

    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Plot grouped bar chart with clean headroom
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=160)
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    names = list(codecs.keys())
    titles = {
        "structured_logs": "Regime 1: Structured JSON Logs",
        "sparse_telemetry": "Regime 2: Sparse Telemetry",
        "skewed_iid_bytes": "Regime 3: Skewed i.i.d. Bytes",
    }
    for ax, reg in zip(axes, regimes):
        means = [results[reg]["summary"][n]["mean"] for n in names]
        stds = [results[reg]["summary"][n]["std"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=colors, edgecolor="#222", linewidth=0.7)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.22)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=9)
        ax.set_title(titles[reg], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Compression Ratio (Lower = Better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.025, f"{m:.3f}",
                    ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle("P11: LZSS vs LZW-12, Canonical Huffman & RLE (12 Seeds, Strictly Lossless)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
