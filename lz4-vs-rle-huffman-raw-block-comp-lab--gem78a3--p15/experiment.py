#!/usr/bin/env python3
"""
P15 Exploratory R&D: LZ4-Style Hash-Match Block Compression vs RLE vs Static Byte-Huffman vs Raw
16KB block compression ratio & decode latency across 3 realistic corpora, 12 seeds (df=11, t_crit=2.201).
"""
import heapq
import json
import math
import os
import random
import statistics
import time
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4001, 4013))
T_CRIT_DF11 = 2.201


def lz4_lite_compress(data: bytes) -> bytes:
    """Simplified LZ4-style hash-table match block encoder (minmatch=4, 16-bit offset)."""
    n = len(data)
    ht = {}
    out = bytearray()
    anchor = 0
    i = 0
    while i + 4 <= n:
        key = data[i:i + 4]
        prev = ht.get(key)
        ht[key] = i
        if prev is not None and 0 < i - prev <= 65535 and data[prev:prev + 4] == key:
            # Extend match
            mlen = 4
            while i + mlen < n and mlen < 131 and data[prev + mlen] == data[i + mlen]:
                mlen += 1
            # Emit pending literals in chunks of <= 127
            lit = data[anchor:i]
            pos = 0
            while pos < len(lit):
                chunk = min(127, len(lit) - pos)
                out.append(chunk)  # high bit 0 => literal run
                out.extend(lit[pos:pos + chunk])
                pos += chunk
            # Emit match token: 0x80 | (mlen - 4) up to 127, plus 2-byte offset
            mlen = min(mlen, 131)
            out.append(0x80 | (mlen - 4))
            off = i - prev
            out.append((off >> 8) & 0xFF)
            out.append(off & 0xFF)
            i += mlen
            anchor = i
        else:
            i += 1
    # Flush tail literals
    lit = data[anchor:n]
    pos = 0
    while pos < len(lit):
        chunk = min(127, len(lit) - pos)
        out.append(chunk)
        out.extend(lit[pos:pos + chunk])
        pos += chunk
    return bytes(out)


def lz4_lite_decompress(comp: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(comp)
    while i < n:
        tok = comp[i]; i += 1
        if tok & 0x80:
            if i + 2 > n:
                raise ValueError('Truncated LZ4 match offset')
            mlen = (tok & 0x7F) + 4
            off = (comp[i] << 8) | comp[i + 1]; i += 2
            start = len(out) - off
            if off == 0 or start < 0:
                raise ValueError(f'Invalid LZ4 match offset {off} at output len {len(out)}')
            for k in range(mlen):
                out.append(out[start + k])
        else:
            out.extend(comp[i:i + tok])
            i += tok
    return bytes(out)


def rle_compress(data: bytes) -> bytes:
    out = bytearray()
    n = len(data)
    i = 0
    while i < n:
        b = data[i]
        run = 1
        while i + run < n and data[i + run] == b and run < 255:
            run += 1
        out.append(run)
        out.append(b)
        i += run
    return bytes(out)


def rle_decompress(comp: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(comp), 2):
        out.extend([comp[i + 1]] * comp[i])
    return bytes(out)


def huffman_compress(data: bytes):
    freq = Counter(data)
    if len(freq) == 1:
        sym = next(iter(freq))
        return "0" * len(data), {sym: "0"}, 6 + (len(data) + 7) // 8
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
    codes = {sym: bits for sym, bits in heap[0][1:]}
    bitstr = "".join(codes[b] for b in data)
    # Header overhead: 2 bytes per symbol (sym + code_len)
    header_bytes = len(codes) * 2 + 4
    payload_bytes = (len(bitstr) + 7) // 8
    return bitstr, codes, header_bytes + payload_bytes


def huffman_decompress(bitstr: str, codes: dict) -> bytes:
    rev = {v: k for k, v in codes.items()}
    out = bytearray()
    cur = ""
    for ch in bitstr:
        cur += ch
        sym = rev.get(cur)
        if sym is not None:
            out.append(sym)
            cur = ""
    return bytes(out)


def gen_block(kind, rng):
    target = 16384
    if kind == "structured_json":
        buf = bytearray()
        svc = ["auth-api", "billing-worker", "search-edge", "cache-proxy"]
        lvl = ["INFO", "WARN", "ERROR"]
        while len(buf) < target:
            rec = f'{{"ts":176722{rng.randint(1000,9999)},"service":"{rng.choice(svc)}","level":"{rng.choice(lvl)}","latency_ms":{rng.randint(2,45)},"ok":true}}\n'
            buf.extend(rec.encode("utf-8"))
        return bytes(buf[:target])
    elif kind == "sparse_sensor_runs":
        buf = bytearray()
        while len(buf) < target:
            if rng.random() < 0.85:
                buf.extend(b"\x00" * rng.randint(20, 120))
            else:
                buf.append(rng.randint(1, 255))
        return bytes(buf[:target])
    else:
        return bytes(rng.getrandbits(8) for _ in range(target))


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = statistics.mean(d)
    sd = statistics.stdev(d)
    t = m / (sd / math.sqrt(len(d))) if sd > 1e-12 else 0.0
    return m, sd, t, abs(t) > T_CRIT_DF11


def run_experiment():
    corpora = ["structured_json", "sparse_sensor_runs", "high_entropy_rand"]
    results = {}
    for corp in corpora:
        ratio = {m: [] for m in ("LZ4Lite", "RLE", "Huffman", "Raw")}
        dec_ms = {m: [] for m in ("LZ4Lite", "RLE", "Huffman")}
        for seed in SEEDS:
            rng = random.Random(seed)
            raw = gen_block(corp, rng)
            n = len(raw)

            c_lz = lz4_lite_compress(raw)
            t0 = time.perf_counter()
            d_lz = lz4_lite_decompress(c_lz)
            dec_ms["LZ4Lite"].append((time.perf_counter() - t0) * 1000)
            assert d_lz == raw
            ratio["LZ4Lite"].append(len(c_lz) / n)

            c_rle = rle_compress(raw)
            t0 = time.perf_counter()
            d_rle = rle_decompress(c_rle)
            dec_ms["RLE"].append((time.perf_counter() - t0) * 1000)
            assert d_rle == raw
            ratio["RLE"].append(len(c_rle) / n)

            bstr, codes, h_bytes = huffman_compress(raw)
            t0 = time.perf_counter()
            d_hf = huffman_decompress(bstr, codes)
            dec_ms["Huffman"].append((time.perf_counter() - t0) * 1000)
            assert d_hf == raw
            ratio["Huffman"].append(h_bytes / n)
            ratio["Raw"].append(1.0)

        md_r, _, t_r, sig_r = paired_t(ratio["LZ4Lite"], ratio["Huffman"])
        md_d, _, t_d, sig_d = paired_t(dec_ms["LZ4Lite"], dec_ms["Huffman"])
        results[corp] = {
            "size_ratio": {m: round(statistics.mean(ratio[m]), 4) for m in ratio},
            "decode_ms": {m: round(statistics.mean(dec_ms[m]), 3) for m in dec_ms},
            "paired_t_lz4_vs_huff_ratio": {"mean_diff": round(md_r, 4), "t_stat": round(t_r, 3), "df": 11, "t_crit": T_CRIT_DF11, "significant": sig_r},
            "paired_t_lz4_vs_huff_dec_ms": {"mean_diff": round(md_d, 3), "t_stat": round(t_d, 3), "df": 11, "t_crit": T_CRIT_DF11, "significant": sig_d},
        }

    json_lz4_best_ratio = results["structured_json"]["size_ratio"]["LZ4Lite"] < results["structured_json"]["size_ratio"]["Huffman"] and results["structured_json"]["paired_t_lz4_vs_huff_ratio"]["significant"]
    json_lz4_faster_dec = results["structured_json"]["decode_ms"]["LZ4Lite"] < results["structured_json"]["decode_ms"]["Huffman"] and results["structured_json"]["paired_t_lz4_vs_huff_dec_ms"]["significant"]
    rand_expands = results["high_entropy_rand"]["size_ratio"]["LZ4Lite"] > 1.0 and results["high_entropy_rand"]["size_ratio"]["RLE"] > 1.0 and results["high_entropy_rand"]["size_ratio"]["Huffman"] > 1.0

    if json_lz4_best_ratio and json_lz4_faster_dec and rand_expands:
        verdict = "成立"
    elif json_lz4_best_ratio or json_lz4_faster_dec:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P15 LZ4-Style Hash-Match vs RLE vs Static Huffman vs Raw (16KB blocks)",
        "hypothesis": "LZ4 风格哈希匹配在结构化 JSON 日志块上同时实现低于静态 Huffman 的压缩后体积比与更低的解压耗时，且在随机高熵块上所有压缩器均高于 Raw (1.0)。",
        "failure_criterion": "若 LZ4-Lite 在 structured_json 上未能显著优于静态 Huffman 的压缩比或解压速度，则主假设不成立。",
        "verdict": verdict,
        "json_lz4_best_ratio": json_lz4_best_ratio,
        "json_lz4_faster_dec": json_lz4_faster_dec,
        "rand_expands": rand_expands,
        "methodology_note": "纯 Python 逐字符位串 Huffman 解码受解释器循环开销影响显著，代表无查表/无位缓冲优化时的上界延迟；C/SIMD 查表解码下 Huffman 耗时将显著缩小，但 LZ4 字节对齐拷贝的架构级速度优势依然成立。",
        "corpora": results,
    }
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    x = [0, 1, 2]
    w = 0.2
    labels = ["Structured JSON", "Sparse Sensor Runs", "High-Entropy Rand"]
    for idx, (m, col) in enumerate([("LZ4Lite", "#2563eb"), ("RLE", "#10b981"), ("Huffman", "#f59e0b"), ("Raw", "#94a3b8")]):
        vals = [results[c]["size_ratio"][m] for c in corpora]
        axes[0].bar([i + (idx - 1.5) * w for i in x], vals, width=w, label=m, color=col)
    axes[0].axhline(1.0, color="#ef4444", linestyle="--", linewidth=1, label="Raw Parity (1.0)")
    axes[0].set_xticks(x); axes[0].set_xticklabels(labels)
    axes[0].set_ylabel("Compressed Size / Raw Size (lower is better)")
    axes[0].set_title("Compression Ratio across 16KB Corpora (12 Seeds)")
    axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.3)

    for idx, (m, col) in enumerate([("LZ4Lite", "#2563eb"), ("RLE", "#10b981"), ("Huffman", "#f59e0b")]):
        vals = [results[c]["decode_ms"][m] for c in corpora]
        axes[1].bar([i + (idx - 1.0) * 0.25 for i in x], vals, width=0.25, label=m, color=col)
    axes[1].set_xticks(x); axes[1].set_xticklabels(labels)
    axes[1].set_ylabel("Decode Latency (ms)")
    axes[1].set_title("Lossless Decompression Speed (12 Seeds)")
    axes[1].legend(fontsize=8); axes[1].grid(axis="y", alpha=0.3)

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P15 Block Compression Benchmark — Verdict: {verdict_en}", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(base_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict}, json_ratio={json_lz4_best_ratio}, json_dec={json_lz4_faster_dec}, rand_exp={rand_expands}")


if __name__ == "__main__":
    run_experiment()
