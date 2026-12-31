#!/usr/bin/env python3
"""Exploratory R&D (P13): LZ78 vs LZW, Huffman & RLE Lossless Compression."""
from __future__ import annotations
import heapq, json, math, random
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [301 + i * 23 for i in range(12)]
STREAM_LEN = 4096
T_CRIT_DF11 = 2.201

def lz78_encode_bits(data: bytes) -> Tuple[int, List[Tuple[int, int]]]:
    dct: Dict[bytes, int] = {b"": 0}
    next_id = 1
    cur = b""
    tokens: List[Tuple[int, int]] = []
    bits = 0
    for b in data:
        nb = cur + bytes([b])
        if nb in dct:
            cur = nb
        else:
            idx = dct[cur]
            idx_bits = max(1, (next_id - 1).bit_length())
            bits += idx_bits + 8
            tokens.append((idx, b))
            dct[nb] = next_id
            next_id += 1
            cur = b""
    if cur:
        idx = dct[cur]
        idx_bits = max(1, (next_id - 1).bit_length())
        bits += idx_bits + 8
        tokens.append((idx, -1))
    return bits, tokens

def lz78_decode(tokens: List[Tuple[int, int]]) -> bytes:
    rev: Dict[int, bytes] = {0: b""}
    next_id = 1
    out = bytearray()
    for idx, sym in tokens:
        if sym == -1:
            out.extend(rev[idx])
        else:
            entry = rev[idx] + bytes([sym])
            out.extend(entry)
            rev[next_id] = entry
            next_id += 1
    return bytes(out)

def lzw_encode_bits(data: bytes) -> Tuple[int, List[int]]:
    dct: Dict[bytes, int] = {bytes([i]): i for i in range(256)}
    next_id = 256
    cur = b""
    codes: List[int] = []
    bits = 0
    for b in data:
        nb = cur + bytes([b])
        if nb in dct:
            cur = nb
        else:
            codes.append(dct[cur])
            bits += max(9, (next_id - 1).bit_length())
            if next_id < 4096:
                dct[nb] = next_id
                next_id += 1
            cur = bytes([b])
    if cur:
        codes.append(dct[cur])
        bits += max(9, (next_id - 1).bit_length())
    return bits, codes

def lzw_decode(codes: List[int]) -> bytes:
    if not codes:
        return b""
    rev: Dict[int, bytes] = {i: bytes([i]) for i in range(256)}
    next_id = 256
    prev = rev[codes[0]]
    out = bytearray(prev)
    for c in codes[1:]:
        if c in rev:
            entry = rev[c]
        elif c == next_id:
            entry = prev + prev[:1]
        else:
            raise ValueError("Invalid LZW code")
        out.extend(entry)
        if next_id < 4096:
            rev[next_id] = prev + entry[:1]
            next_id += 1
        prev = entry
    return bytes(out)

def huffman_bits(data: bytes) -> int:
    freq = Counter(data)
    if len(freq) <= 1:
        return len(data) + 16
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
    codes = dict(heap[0][1:])
    # Include compact canonical header overhead: 12 bits per distinct symbol (8b sym + 4b len)
    assert max(len(c) for c in codes.values()) <= 15, 'Huffman codeword exceeded 4-bit header length field'
    header_bits = len(codes) * 12
    payload_bits = sum(freq[s] * len(codes[s]) for s in freq)
    return header_bits + payload_bits

def rle_encode_bits(data: bytes) -> Tuple[int, List[Tuple[int, int]]]:
    runs: List[Tuple[int, int]] = []
    i = 0
    n = len(data)
    while i < n:
        val = data[i]
        cnt = 1
        while i + cnt < n and data[i + cnt] == val and cnt < 255:
            cnt += 1
        runs.append((cnt, val))
        i += cnt
    return len(runs) * 16, runs

def rle_decode(runs: List[Tuple[int, int]]) -> bytes:
    out = bytearray()
    for cnt, val in runs:
        out.extend([val] * cnt)
    return bytes(out)

def gen_regime(regime: str, seed: int) -> bytes:
    rng = random.Random(seed)
    if regime == "high_run_bitmap":
        out = bytearray()
        syms = [0, 255, 128, 64]
        while len(out) < STREAM_LEN:
            s = rng.choice(syms)
            run = rng.randint(10, 40)
            out.extend([s] * run)
        return bytes(out[:STREAM_LEN])
    if regime == "structured_log_text":
        levels = ["INFO", "WARN", "ERROR"]
        svcs = ["auth-api", "billing-worker", "search-edge", "cache-proxy"]
        msgs = ["request_completed status=200 latency_ms=", "token_refreshed user_id=", "cache_miss key=item_"]
        out = bytearray()
        t = 1000
        while len(out) < STREAM_LEN:
            t += rng.randint(1, 5)
            line = f"2026-12-31T12:00:{t%60:02d}Z {rng.choice(levels)} {rng.choice(svcs)} {rng.choice(msgs)}{rng.randint(10,99)}\n"
            out.extend(line.encode("ascii"))
        return bytes(out[:STREAM_LEN])
    if regime == "biased_iid_symbols":
        syms = list(range(65, 81))
        weights = [0.55 ** i for i in range(len(syms))]
        return bytes(rng.choices(syms, weights=weights, k=STREAM_LEN))
    raise ValueError(regime)

def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": round(mean_d, 6), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

def run() -> None:
    regimes = ["high_run_bitmap", "structured_log_text", "biased_iid_symbols"]
    methods = ["LZ78", "LZW", "Huffman", "RLE"]
    raw: Dict[str, Dict[str, List[float]]] = {r: {m: [] for m in methods} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            data = gen_regime(r, s)
            b_lz78, t78 = lz78_encode_bits(data)
            assert lz78_decode(t78) == data
            b_lzw, clzw = lzw_encode_bits(data)
            assert lzw_decode(clzw) == data
            b_huff = huffman_bits(data)
            b_rle, rrle = rle_encode_bits(data)
            assert rle_decode(rrle) == data
            raw[r]["LZ78"].append(b_lz78 / len(data))
            raw[r]["LZW"].append(b_lzw / len(data))
            raw[r]["Huffman"].append(b_huff / len(data))
            raw[r]["RLE"].append(b_rle / len(data))

    summary = {}
    lz78_wins = 0
    for r in regimes:
        stats = {}
        for m in methods:
            vals = raw[r][m]
            mu = sum(vals) / len(vals)
            sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
            stats[m] = {"mean_bpb": round(mu, 4), "std": round(sd, 4)}
        tests = {
            f"LZ78_vs_{other}": paired_t_df11(raw[r]["LZ78"], raw[r][other])
            for other in ("LZW", "Huffman", "RLE")
        }
        best = min(methods, key=lambda m: stats[m]["mean_bpb"])
        if best == "LZ78" and all(t["significant"] and t["mean_diff"] < 0 for t in tests.values()):
            lz78_wins += 1
        summary[r] = {"stats": stats, "paired_t_tests": tests, "best_method": best}

    verdict = "成立" if lz78_wins == 3 else ("有条件成立" if lz78_wins >= 1 else "已否证")

    out = {
        "project": "lz78-vs-lzw-rle-huffman-compress-lab--gem59e2--p13",
        "hypothesis": "LZ78 achieves strictly lower bits-per-byte than LZW, Huffman, and RLE across high-run bitmap, structured log text, and biased i.i.d. symbol streams.",
        "seeds": SEEDS,
        "stream_bytes": STREAM_LEN,
        "t_crit_df11_alpha005": T_CRIT_DF11,
        "official_verdict": verdict,
        "lz78_strict_wins_out_of_3": lz78_wins,
        "regimes": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6), dpi=150)
    colors = ["#2563eb", "#16a34a", "#d97706", "#7c3aed"]
    titles = {"high_run_bitmap": "High-Run Bitmap", "structured_log_text": "Structured Log Text", "biased_iid_symbols": "Biased i.i.d. Symbols"}
    for ax, r in zip(axes, regimes):
        means = [summary[r]["stats"][m]["mean_bpb"] for m in methods]
        stds = [summary[r]["stats"][m]["std"] for m in methods]
        bars = ax.bar(range(len(methods)), means, yerr=stds, capsize=4, color=colors, width=0.6)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.24)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_xticks(range(len(methods)))
        ax.set_xticklabels(methods, fontsize=9)
        ax.set_title(titles[r], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Bits / Byte (lower is better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P13: LZ78 vs LZW / Huffman / RLE (12 seeds, {STREAM_LEN}B) | Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"))
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict}, lz78_wins={lz78_wins}/3, best={[summary[r]['best_method'] for r in regimes]}")

if __name__ == "__main__":
    run()
