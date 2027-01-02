#!/usr/bin/env python3
"""
Exploratory R&D Lab P13:
Simple-16 vs LEB128 Varint vs Elias-Delta vs Fixed-32 Lossless Integer Compression.

Evaluates 4 lossless codecs across 12 seeds (N=12,000 positive integers per workload) on
4 distributions: Zipf(1.2), Zipf(1.8), Zipf(2.5), and UniformLarge [1..1,000,000].
Verifies 100% lossless round-trip equality on every seed and codec, computes paired t-tests
(df=11, t_crit=2.201), and emits an honest official verdict.
"""

from __future__ import annotations

import json
import math
import statistics
import struct
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = list(range(301, 313))  # 12 seeds
N_INTS = 12000
T_CRIT_11 = 2.201

# Simple-16 selector table (Zhang et al. 2008): 16 modes packing 28 payload bits per 32-bit word.
# Each entry is a list of bit-widths for the integers packed in that word (sum <= 28).
SIMPLE16_MODES: List[Tuple[int, ...]] = [
    (1,) * 28,
    (2,) * 7 + (1,) * 14,
    (1,) * 7 + (2,) * 7 + (1,) * 7,
    (1,) * 14 + (2,) * 7,
    (2,) * 14,
    (4,) * 1 + (3,) * 8,
    (3,) * 1 + (4,) * 4 + (3,) * 3,
    (4,) * 7,
    (5,) * 4 + (4,) * 2,
    (4,) * 2 + (5,) * 4,
    (6,) * 3 + (5,) * 2,
    (5,) * 2 + (6,) * 3,
    (7,) * 4,
    (10,) * 1 + (9,) * 2,
    (14,) * 2,
    (28,) * 1,
]
SIMPLE16_LIMITS = [tuple((1 << b) - 1 for b in mode) for mode in SIMPLE16_MODES]


def encode_simple16(vals: List[int]) -> bytes:
    """Lossless Simple-16 encoding for non-negative integers in [0, 2^28 - 1]."""
    words: List[int] = []
    n = len(vals)
    i = 0
    while i < n:
        packed = False
        for mode_idx in range(16):
            widths = SIMPLE16_MODES[mode_idx]
            limits = SIMPLE16_LIMITS[mode_idx]
            cnt = len(widths)
            if i + cnt > n:
                continue
            ok = True
            for j in range(cnt):
                if vals[i + j] > limits[j]:
                    ok = False
                    break
            if ok:
                w = mode_idx << 28
                shift = 0
                for j in range(cnt):
                    w |= vals[i + j] << shift
                    shift += widths[j]
                words.append(w)
                i += cnt
                packed = True
                break
        if not packed:
            # Tail fallback: use mode 15 (single 28-bit integer)
            w = (15 << 28) | vals[i]
            words.append(w)
            i += 1
    return struct.pack(f"<{len(words)}I", *words)


def decode_simple16(buf: bytes, n: int) -> List[int]:
    num_words = len(buf) // 4
    words = struct.unpack(f"<{num_words}I", buf)
    out: List[int] = []
    for w in words:
        mode_idx = (w >> 28) & 0xF
        widths = SIMPLE16_MODES[mode_idx]
        shift = 0
        for b in widths:
            out.append((w >> shift) & ((1 << b) - 1))
            shift += b
            if len(out) == n:
                return out
    return out[:n]


def encode_varint(vals: List[int]) -> bytes:
    out = bytearray()
    for v in vals:
        while v >= 0x80:
            out.append((v & 0x7F) | 0x80)
            v >>= 7
        out.append(v)
    return bytes(out)


def decode_varint(buf: bytes, n: int) -> List[int]:
    out: List[int] = []
    val = 0
    shift = 0
    for b in buf:
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            out.append(val)
            val = 0
            shift = 0
        else:
            shift += 7
    return out[:n]


def encode_elias_delta(vals: List[int]) -> bytes:
    """Lossless Elias-Delta bit-level coding (encodes v+1 >= 1)."""
    bit_buf = 0
    bit_len = 0
    out = bytearray()
    for raw in vals:
        v = raw + 1
        L = v.bit_length()       # floor(log2(v)) + 1 >= 1
        M = L.bit_length()       # floor(log2(L)) + 1 >= 1
        # Emit (M-1) zeros, then L in M bits, then lower (L-1) bits of v
        code_bits = (M - 1) + M + (L - 1)
        code_val = (L << (L - 1)) | (v & ((1 << (L - 1)) - 1))
        bit_buf = (bit_buf << code_bits) | code_val
        bit_len += code_bits
        while bit_len >= 8:
            bit_len -= 8
            out.append((bit_buf >> bit_len) & 0xFF)
            bit_buf &= (1 << bit_len) - 1
    if bit_len > 0:
        out.append((bit_buf << (8 - bit_len)) & 0xFF)
    return bytes(out)


def decode_elias_delta(buf: bytes, n: int) -> List[int]:
    out: List[int] = []
    byte_idx = 0
    bit_pos = 7
    nb = len(buf)

    def read_bit() -> int:
        nonlocal byte_idx, bit_pos
        b = (buf[byte_idx] >> bit_pos) & 1
        bit_pos -= 1
        if bit_pos < 0:
            bit_pos = 7
            byte_idx += 1
        return b

    def read_bits(k: int) -> int:
        val = 0
        for _ in range(k):
            val = (val << 1) | read_bit()
        return val

    for _ in range(n):
        zeros = 0
        while byte_idx < nb and read_bit() == 0:
            zeros += 1
        L = (1 << zeros) | read_bits(zeros)
        rem = read_bits(L - 1)
        v = (1 << (L - 1)) | rem
        out.append(v - 1)
    return out


def encode_fixed32(vals: List[int]) -> bytes:
    return struct.pack(f"<{len(vals)}I", *vals)


def decode_fixed32(buf: bytes, n: int) -> List[int]:
    return list(struct.unpack(f"<{n}I", buf))


def gen_workload(name: str, seed: int, n: int) -> List[int]:
    rng = np.random.default_rng(seed)
    if name.startswith("zipf_"):
        alpha = float(name.split("_")[1])
        # Shift by -1 so gaps start at 0, cap at 2^27 to keep valid for Simple-16
        arr = np.minimum(rng.zipf(alpha, size=n) - 1, (1 << 27) - 1)
        return [int(x) for x in arr]
    elif name == "uniform_large":
        arr = rng.integers(0, 1_000_000, size=n)
        return [int(x) for x in arr]
    raise ValueError(name)


def paired_t(a: List[float], b: List[float]) -> Tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    m = statistics.mean(diffs)
    s = statistics.stdev(diffs)
    return m, (m / (s / math.sqrt(len(diffs))) if s > 0 else (float("inf") if m != 0 else 0.0))


def run_experiment() -> dict:
    workloads = ["zipf_1.2", "zipf_1.8", "zipf_2.5", "uniform_large"]
    codecs = {
        "simple16": (encode_simple16, decode_simple16),
        "varint_leb128": (encode_varint, decode_varint),
        "elias_delta": (encode_elias_delta, decode_elias_delta),
        "fixed32": (encode_fixed32, decode_fixed32),
    }
    results: Dict[str, dict] = {"workloads": {}, "seeds": SEEDS, "n_ints": N_INTS}

    for wl in workloads:
        raw: Dict[str, Dict[str, List[float]]] = {
            c: {"bits_per_int": [], "decode_mints_s": []} for c in codecs
        }
        for seed in SEEDS:
            data = gen_workload(wl, seed * 10 + workloads.index(wl), N_INTS)
            for cname, (enc, dec) in codecs.items():
                buf = enc(data)
                t0 = time.perf_counter()
                rec = dec(buf, N_INTS)
                t1 = time.perf_counter()
                assert rec == data, f"Lossless round-trip failed for {cname} on {wl} seed={seed}"
                raw[cname]["bits_per_int"].append((len(buf) * 8.0) / N_INTS)
                raw[cname]["decode_mints_s"].append((N_INTS / max(1e-9, t1 - t0)) / 1e6)

        summary = {}
        for cname in codecs:
            summary[cname] = {
                "bits_per_int_mean": round(statistics.mean(raw[cname]["bits_per_int"]), 4),
                "bits_per_int_std": round(statistics.stdev(raw[cname]["bits_per_int"]), 4),
                "decode_mints_s_mean": round(statistics.mean(raw[cname]["decode_mints_s"]), 4),
                "decode_mints_s_std": round(statistics.stdev(raw[cname]["decode_mints_s"]), 4),
            }
        results["workloads"][wl] = {"summary": summary, "raw": raw}

    # Evaluate primary hypothesis on Zipf(1.8) inverted-index gaps
    z18 = results["workloads"]["zipf_1.8"]["raw"]
    s16_b = z18["simple16"]["bits_per_int"]
    var_b = z18["varint_leb128"]["bits_per_int"]
    ed_b = z18["elias_delta"]["bits_per_int"]

    bpi_red_vs_varint = (statistics.mean(var_b) - statistics.mean(s16_b)) / statistics.mean(var_b) * 100.0
    _, t_s16_vs_varint = paired_t(var_b, s16_b)
    _, t_s16_vs_ed = paired_t(ed_b, s16_b)

    # Also check UniformLarge stress regime
    ul = results["workloads"]["uniform_large"]["summary"]
    s16_worse_uniform = ul["simple16"]["bits_per_int_mean"] > ul["varint_leb128"]["bits_per_int_mean"]

    cond_zipf_gain = (bpi_red_vs_varint >= 25.0) and (t_s16_vs_varint > T_CRIT_11)
    if cond_zipf_gain and not s16_worse_uniform:
        verdict = "成立"
    elif cond_zipf_gain and s16_worse_uniform:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    results["hypothesis_test"] = {
        "eval_workload": "zipf_1.8",
        "bits_reduction_pct_simple16_vs_varint": round(bpi_red_vs_varint, 2),
        "t_stat_varint_minus_simple16": round(t_s16_vs_varint, 3),
        "t_stat_elias_delta_minus_simple16": round(t_s16_vs_ed, 3),
        "uniform_large_simple16_bpi": ul["simple16"]["bits_per_int_mean"],
        "uniform_large_varint_bpi": ul["varint_leb128"]["bits_per_int_mean"],
        "s16_loses_on_uniform_large": s16_worse_uniform,
        "df": 11,
        "t_crit_alpha005": T_CRIT_11,
        "official_verdict": verdict,
    }
    return results


def make_plot(res: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=160)
    wls = ["zipf_1.2", "zipf_1.8", "zipf_2.5", "uniform_large"]
    wl_lbls = ["Zipf(1.2)", "Zipf(1.8)", "Zipf(2.5)", "Uniform\n[0..1M]"]
    c_keys = ["simple16", "varint_leb128", "elias_delta", "fixed32"]
    c_lbls = ["Simple-16", "Varint (LEB128)", "Elias-Delta", "Fixed-32"]
    cols = ["#2563eb", "#dc2626", "#059669", "#64748b"]

    # Panel 1: Bits per Integer across 4 workloads
    ax = axes[0]
    x = np.arange(len(wls))
    w = 0.2
    for idx, (ck, cl, col) in enumerate(zip(c_keys, c_lbls, cols)):
        ys = [res["workloads"][wl]["summary"][ck]["bits_per_int_mean"] for wl in wls]
        ax.bar(x + (idx - 1.5) * w, ys, width=w, label=cl, color=col, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(wl_lbls, fontsize=8.5)
    ax.set_ylabel("Bits per Integer (lower is better)")
    ax.set_title("A. Compression Ratio Across Workloads")
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax.set_ylim(0, 42)
    ax.legend(fontsize=8, loc="upper left", ncol=2)

    # Panel 2: Decode Throughput on Zipf(1.8)
    ax = axes[1]
    z18 = res["workloads"]["zipf_1.8"]["summary"]
    ys = [z18[ck]["decode_mints_s_mean"] for ck in c_keys]
    es = [z18[ck]["decode_mints_s_std"] for ck in c_keys]
    bars = ax.bar(np.arange(4), ys, yerr=es, color=cols, capsize=4, alpha=0.9)
    for b_bar, v, e in zip(bars, ys, es):
        ax.text(b_bar.get_x() + b_bar.get_width() / 2, v + e + max(ys) * 0.025, f"{v:.2f}", ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(np.arange(4))
    ax.set_xticklabels(["Simple-16", "Varint", "Elias-\nDelta", "Fixed-32"], fontsize=8.5)
    ax.set_ylabel("Decode Throughput (M ints/sec)")
    ax.set_title("B. Decode Speed on Zipf(1.8) (Python)")
    ax.set_ylim(0, max(y + e for y, e in zip(ys, es)) * 1.18)
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)

    # Panel 3: Seed-by-seed Savings (Varint - Simple16) on Zipf(1.8)
    ax = axes[2]
    r18 = res["workloads"]["zipf_1.8"]["raw"]
    diffs = [v - s for v, s in zip(r18["varint_leb128"]["bits_per_int"], r18["simple16"]["bits_per_int"])]
    ax.bar(np.arange(1, 13), diffs, color="#2563eb", alpha=0.85)
    ax.axhline(statistics.mean(diffs), color="#dc2626", linestyle="--", linewidth=1.6,
               label=f"Mean={statistics.mean(diffs):.2f} b/int (t={res['hypothesis_test']['t_stat_varint_minus_simple16']:.1f})")
    ax.set_xlabel("Seed Index (1..12)")
    ax.set_ylabel("Bits/Int Saved (Varint - Simple-16)")
    ax.set_title("C. Paired Compression Gain on Zipf(1.8)")
    ax.set_xticks(range(1, 13))
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8, loc="lower right")

    v_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}.get(res["hypothesis_test"]["official_verdict"], "UNKNOWN")
    fig.suptitle(
        f"Lossless Integer Compression (12 Seeds, N=12,000) — Verdict: {v_en}",
        fontsize=11, fontweight="bold"
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    res = run_experiment()
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(res, out_dir / "benchmark_plot.png")
    ht = res["hypothesis_test"]
    z18 = res["workloads"]["zipf_1.8"]["summary"]
    print(
        f"P13_DONE: verdict={ht['official_verdict']} | "
        f"s16_vs_varint_red={ht['bits_reduction_pct_simple16_vs_varint']}% (t={ht['t_stat_varint_minus_simple16']}) | "
        f"zipf1.8_bpi: s16={z18['simple16']['bits_per_int_mean']} var={z18['varint_leb128']['bits_per_int_mean']} "
        f"ed={z18['elias_delta']['bits_per_int_mean']} | "
        f"unif_s16={ht['uniform_large_simple16_bpi']} vs unif_var={ht['uniform_large_varint_bpi']}"
    )


if __name__ == "__main__":
    main()
