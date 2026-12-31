#!/usr/bin/env python3
"""
P12 Exploratory R&D: Simple-8b (64-bit word-aligned) vs LEB128 Varint vs Fixed-Block BitPacking (128-int) vs Raw-32
Inverted-index gap integer compression benchmark across 12 seeds (df=11, t_crit=2.201).
"""
import json
import math
import os
import random
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(2001, 2013))
T_CRIT_DF11 = 2.201

S8B_MODES = [
    (2, 60, 1), (3, 30, 2), (4, 20, 3), (5, 15, 4), (6, 12, 5),
    (7, 10, 6), (8, 8, 7), (9, 7, 8), (10, 6, 10), (11, 5, 12),
    (12, 4, 15), (13, 3, 20), (14, 2, 30), (15, 1, 60),
]


def simple8b_encode(nums):
    words = []
    i = 0
    n = len(nums)
    max_60 = (1 << 60) - 1
    while i < n:
        if nums[i] < 0 or nums[i] > max_60:
            raise ValueError(f"Simple-8b requires 0 <= x < 2^60, got {nums[i]}")
        if nums[i] == 0:
            run = 0
            while i + run < n and nums[i + run] == 0 and run < 240:
                run += 1
            if run == 240:
                words.append(0 << 60)
                i += 240
                continue
            elif run >= 120:
                words.append(1 << 60)
                i += 120
                continue
        packed = False
        for sel, cnt, bits in S8B_MODES:
            take = min(cnt, n - i)
            limit = (1 << bits) - 1
            ok = True
            for j in range(take):
                if nums[i + j] > limit:
                    ok = False
                    break
            if ok and (take == cnt or i + take == n):
                w = sel << 60
                for j in range(take):
                    w |= (nums[i + j] << (j * bits))
                words.append(w)
                i += take
                packed = True
                break
        if not packed:
            w = (15 << 60) | nums[i]
            words.append(w)
            i += 1
    return words


def simple8b_decode(words, total_n):
    out = []
    mode_map = {sel: (cnt, bits) for sel, cnt, bits in S8B_MODES}
    for w in words:
        sel = w >> 60
        if sel == 0:
            out.extend([0] * min(240, total_n - len(out)))
        elif sel == 1:
            out.extend([0] * min(120, total_n - len(out)))
        else:
            cnt, bits = mode_map[sel]
            mask = (1 << bits) - 1
            rem = min(cnt, total_n - len(out))
            payload = w
            for j in range(rem):
                out.append((payload >> (j * bits)) & mask)
    return out


def varint_encode(nums):
    buf = bytearray()
    for v in nums:
        while v >= 0x80:
            buf.append((v & 0x7F) | 0x80)
            v >>= 7
        buf.append(v)
    return buf


def varint_decode(buf):
    out = []
    val = 0
    shift = 0
    for b in buf:
        val |= (b & 0x7F) << shift
        if b < 0x80:
            out.append(val)
            val = 0
            shift = 0
        else:
            shift += 7
    return out


def bitpack_block_encode(nums, block_size=128):
    """Real bit-level Fixed-Block BitPacking: 1-byte bitwidth header + packed bytes per block."""
    out = bytearray()
    for i in range(0, len(nums), block_size):
        blk = nums[i:i + block_size]
        mx = max(blk) if blk else 0
        bw = mx.bit_length() if mx > 0 else 0
        out.append(bw)
        if bw == 0:
            continue
        acc = 0
        bits_in_acc = 0
        for v in blk:
            acc |= (v << bits_in_acc)
            bits_in_acc += bw
            while bits_in_acc >= 8:
                out.append(acc & 0xFF)
                acc >>= 8
                bits_in_acc -= 8
        if bits_in_acc > 0:
            out.append(acc & 0xFF)
    return bytes(out)


def bitpack_block_decode(buf, total_n, block_size=128):
    out = []
    pos = 0
    while len(out) < total_n:
        bw = buf[pos]; pos += 1
        cnt = min(block_size, total_n - len(out))
        if bw == 0:
            out.extend([0] * cnt)
            continue
        n_bytes = (cnt * bw + 7) // 8
        chunk = buf[pos:pos + n_bytes]; pos += n_bytes
        acc = int.from_bytes(chunk, "little")
        mask = (1 << bw) - 1
        for _ in range(cnt):
            out.append(acc & mask)
            acc >>= bw
    return out


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = statistics.mean(d)
    sd = statistics.stdev(d)
    if sd <= 1e-12:
        if abs(m) <= 1e-12:
            return m, sd, 0.0, False
        return m, sd, math.copysign(999.0, m), True
    t = m / (sd / math.sqrt(len(d)))
    return m, sd, t, abs(t) > T_CRIT_DF11


def gen_dataset(kind, n, rng):
    if kind == "dense_small":
        return [min(15, int(-math.log(max(1e-9, rng.random())) / 0.45)) for _ in range(n)]
    elif kind == "mixed_outliers":
        return [rng.randint(50000, 500000) if rng.random() < 0.03 else rng.randint(0, 12) for _ in range(n)]
    else:
        return [rng.randint(0, 65535) for _ in range(n)]


def run_experiment():
    N = 10000
    datasets = ["dense_small", "mixed_outliers", "uniform_16bit"]
    results = {}

    for ds in datasets:
        bpi = {m: [] for m in ("Simple8b", "Varint", "BitPack128", "Raw32")}
        dec_ms = {m: [] for m in ("Simple8b", "Varint", "BitPack128")}
        for seed in SEEDS:
            rng = random.Random(seed)
            nums = gen_dataset(ds, N, rng)

            words = simple8b_encode(nums)
            t0 = time.perf_counter()
            dec_s8 = simple8b_decode(words, N)
            dec_ms["Simple8b"].append((time.perf_counter() - t0) * 1000)
            assert dec_s8 == nums, "Simple8b lossless check failed!"
            bpi["Simple8b"].append((len(words) * 8.0 * 8.0) / N)

            vbuf = varint_encode(nums)
            t0 = time.perf_counter()
            dec_v = varint_decode(vbuf)
            dec_ms["Varint"].append((time.perf_counter() - t0) * 1000)
            assert dec_v == nums, "Varint lossless check failed!"
            bpi["Varint"].append((len(vbuf) * 8.0) / N)

            bp_buf = bitpack_block_encode(nums, 128)
            t0 = time.perf_counter()
            dec_bp = bitpack_block_decode(bp_buf, N, 128)
            dec_ms["BitPack128"].append((time.perf_counter() - t0) * 1000)
            assert dec_bp == nums, "BitPack128 lossless check failed!"
            bpi["BitPack128"].append((len(bp_buf) * 8.0) / N)
            bpi["Raw32"].append(32.0)

        md_v, _, t_v, sig_v = paired_t(bpi["Simple8b"], bpi["Varint"])
        md_bp, _, t_bp, sig_bp = paired_t(bpi["Simple8b"], bpi["BitPack128"])
        results[ds] = {
            "bits_per_int": {m: {"mean": round(statistics.mean(bpi[m]), 3), "sd": round(statistics.stdev(bpi[m]), 4)} for m in bpi},
            "decode_ms": {m: round(statistics.mean(dec_ms[m]), 3) for m in dec_ms},
            "paired_t_s8b_vs_varint_bpi": {"mean_diff": round(md_v, 3), "t_stat": round(t_v, 3), "df": 11, "t_crit": T_CRIT_DF11, "significant": sig_v},
            "paired_t_s8b_vs_bitpack_bpi": {"mean_diff": round(md_bp, 3), "t_stat": round(t_bp, 3), "df": 11, "t_crit": T_CRIT_DF11, "significant": sig_bp},
        }

    dense_gain_vs_varint = (results["dense_small"]["bits_per_int"]["Varint"]["mean"] - results["dense_small"]["bits_per_int"]["Simple8b"]["mean"]) / results["dense_small"]["bits_per_int"]["Varint"]["mean"] * 100.0
    mixed_beats_bp = results["mixed_outliers"]["paired_t_s8b_vs_bitpack_bpi"]["mean_diff"] < 0 and results["mixed_outliers"]["paired_t_s8b_vs_bitpack_bpi"]["significant"]
    uniform_loses_bp = results["uniform_16bit"]["bits_per_int"]["Simple8b"]["mean"] > results["uniform_16bit"]["bits_per_int"]["BitPack128"]["mean"]

    if dense_gain_vs_varint >= 15.0 and mixed_beats_bp and not uniform_loses_bp:
        verdict = "成立"
    elif dense_gain_vs_varint >= 15.0 and mixed_beats_bp:
        verdict = "有条件成立"
    elif dense_gain_vs_varint >= 15.0 or mixed_beats_bp:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P12 Simple-8b vs LEB128 Varint vs Fixed-Block BitPacking vs Raw-32",
        "hypothesis": "Simple-8b 在稠密小间隔分布上比 LEB128 Varint 节省 >=15% 比特宽度，并在含 3% 大异常值的混合分布上显著优于 128-int 固定块 BitPacking。",
        "failure_criterion": "若 Simple-8b 在 dense_small 上节省 <15% 且在 mixed_outliers 上未显著优于 BitPack128，则主假设已否证；若两者成立但在 uniform_16bit 上劣于 BitPack128，则为有条件成立。",
        "verdict": verdict,
        "dense_gain_vs_varint_pct": round(dense_gain_vs_varint, 2),
        "mixed_beats_bitpack": mixed_beats_bp,
        "uniform_loses_bitpack": uniform_loses_bp,
        "datasets": results,
    }
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    x = [0, 1, 2]
    w = 0.2
    ds_labels = ["Dense Small", "Mixed + 3% Outliers", "Uniform 16-bit"]
    for idx, (m, col) in enumerate([("Simple8b", "#2563eb"), ("Varint", "#f59e0b"), ("BitPack128", "#10b981"), ("Raw32", "#94a3b8")]):
        vals = [results[d]["bits_per_int"][m]["mean"] for d in datasets]
        axes[0].bar([i + (idx - 1.5) * w for i in x], vals, width=w, label=m, color=col)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(ds_labels)
    axes[0].set_ylabel("Bits per Integer (lower is better)")
    axes[0].set_title("Compression Density (10,000 ints, 12 Seeds)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)

    for idx, (m, col) in enumerate([("Simple8b", "#2563eb"), ("Varint", "#f59e0b"), ("BitPack128", "#10b981")]):
        vals = [results[d]["decode_ms"][m] for d in datasets]
        axes[1].bar([i + (idx - 1.0) * 0.25 for i in x], vals, width=0.25, label=f"{m} Decode", color=col)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(ds_labels)
    axes[1].set_ylabel("Decode Time (ms)")
    axes[1].set_title("Pure-Python Decode Latency (All 3 Lossless Verified)")
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="y", alpha=0.3)

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P12 Integer Compression Benchmark — Verdict: {verdict_en} (Dense gain vs Varint: {dense_gain_vs_varint:.1f}%)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(base_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P12 DONE: verdict={verdict}, dense_gain={dense_gain_vs_varint:.2f}%, mixed_beats_bp={mixed_beats_bp}, uniform_loses_bp={uniform_loses_bp}")


if __name__ == "__main__":
    run_experiment()
