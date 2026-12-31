#!/usr/bin/env python3
"""Chimp XOR vs Gorilla XOR vs Delta-Quantized vs Raw-64 Float Lab (gem66n9-p15).

12-seed reproducible benchmark evaluating lossless floating-point time-series
compression (Chimp VLDB 2022 vs Gorilla VLDB 2015 vs Raw-64) plus a quantized
fixed-point Delta-Varint reference baseline on realistic telemetry streams.
"""
from __future__ import annotations

import json
import math
import random
import statistics
import struct
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def float_to_u64(x: float) -> int:
    return struct.unpack(">Q", struct.pack(">d", x))[0]


def u64_to_float(u: int) -> float:
    return struct.unpack(">d", struct.pack(">Q", u))[0]


def clz64(x: int) -> int:
    return 64 - x.bit_length() if x else 64


def ctz64(x: int) -> int:
    return (x & -x).bit_length() - 1 if x else 64


class BitWriter:
    def __init__(self) -> None:
        self.buf = bytearray()
        self.cur = 0
        self.nbits = 0
        self.total_bits = 0

    def write_bits(self, val: int, n: int) -> None:
        self.total_bits += n
        for shift in range(n - 1, -1, -1):
            self.cur = (self.cur << 1) | ((val >> shift) & 1)
            self.nbits += 1
            if self.nbits == 8:
                self.buf.append(self.cur)
                self.cur = 0
                self.nbits = 0

    def finish(self) -> Tuple[bytes, int]:
        if self.nbits > 0:
            self.buf.append(self.cur << (8 - self.nbits))
        return bytes(self.buf), self.total_bits


class BitReader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.bit_pos = 0

    def read_bits(self, n: int) -> int:
        val = 0
        for _ in range(n):
            byte_i = self.bit_pos >> 3
            bit_i = 7 - (self.bit_pos & 7)
            val = (val << 1) | ((self.data[byte_i] >> bit_i) & 1)
            self.bit_pos += 1
        return val


# ---- Gorilla XOR (Pelkonen et al., VLDB 2015) ----
def gorilla_compress(values: List[float]) -> Tuple[bytes, int]:
    bw = BitWriter()
    if not values:
        return bw.finish()
    prev = float_to_u64(values[0])
    bw.write_bits(prev, 64)
    prev_lead = 64
    prev_trail = 0
    for v in values[1:]:
        cur = float_to_u64(v)
        xor = prev ^ cur
        if xor == 0:
            bw.write_bits(0, 1)
        else:
            bw.write_bits(1, 1)
            lead = min(clz64(xor), 31)
            trail = ctz64(xor)
            if lead >= prev_lead and trail >= prev_trail:
                bw.write_bits(0, 1)
                sig_bits = 64 - prev_lead - prev_trail
                bw.write_bits((xor >> prev_trail) & ((1 << sig_bits) - 1), sig_bits)
            else:
                bw.write_bits(1, 1)
                bw.write_bits(lead, 5)
                sig_bits = 64 - lead - trail
                bw.write_bits(sig_bits - 1, 6)
                bw.write_bits((xor >> trail) & ((1 << sig_bits) - 1), sig_bits)
                prev_lead = lead
                prev_trail = trail
        prev = cur
    return bw.finish()


def gorilla_decompress(data: bytes, count: int) -> List[float]:
    br = BitReader(data)
    if count == 0:
        return []
    prev = br.read_bits(64)
    out = [u64_to_float(prev)]
    prev_lead = 64
    prev_trail = 0
    for _ in range(count - 1):
        if br.read_bits(1) == 0:
            out.append(u64_to_float(prev))
        else:
            if br.read_bits(1) == 0:
                sig_bits = 64 - prev_lead - prev_trail
                xor = br.read_bits(sig_bits) << prev_trail
            else:
                lead = br.read_bits(5)
                sig_bits = br.read_bits(6) + 1
                trail = 64 - lead - sig_bits
                xor = br.read_bits(sig_bits) << trail
                prev_lead = lead
                prev_trail = trail
            prev = prev ^ xor
            out.append(u64_to_float(prev))
    return out


# ---- Chimp XOR (Liakos et al., VLDB 2022) ----
# 3-bit quantized leading zeros table (8 buckets)
CHIMP_LEAD_TABLE = [0, 8, 12, 16, 18, 20, 22, 24]


def _chimp_quantize_lead(lead: int) -> Tuple[int, int]:
    idx = 0
    for i, th in enumerate(CHIMP_LEAD_TABLE):
        if lead >= th:
            idx = i
        else:
            break
    return idx, CHIMP_LEAD_TABLE[idx]


def chimp_compress(values: List[float]) -> Tuple[bytes, int]:
    bw = BitWriter()
    if not values:
        return bw.finish()
    prev = float_to_u64(values[0])
    bw.write_bits(prev, 64)
    prev_lead = 64
    for v in values[1:]:
        cur = float_to_u64(v)
        xor = prev ^ cur
        if xor == 0:
            bw.write_bits(0b00, 2)
            prev_lead = 64
        else:
            raw_lead = clz64(xor)
            q_idx, q_lead = _chimp_quantize_lead(raw_lead)
            trail = ctz64(xor)
            if trail > 6:
                # Case 01: store 3-bit lead + 6-bit center length + significant bits
                bw.write_bits(0b01, 2)
                bw.write_bits(q_idx, 3)
                center_bits = 64 - q_lead - trail
                bw.write_bits(center_bits - 1, 6)
                bw.write_bits((xor >> trail) & ((1 << center_bits) - 1), center_bits)
                prev_lead = 64
            elif q_lead == prev_lead:
                # Case 10: reuse previous leading zeros, no trailing count needed
                bw.write_bits(0b10, 2)
                sig_bits = 64 - q_lead
                bw.write_bits(xor & ((1 << sig_bits) - 1), sig_bits)
            else:
                # Case 11: store new 3-bit leading zeros + remaining bits
                bw.write_bits(0b11, 2)
                bw.write_bits(q_idx, 3)
                sig_bits = 64 - q_lead
                bw.write_bits(xor & ((1 << sig_bits) - 1), sig_bits)
                prev_lead = q_lead
        prev = cur
    return bw.finish()


def chimp_decompress(data: bytes, count: int) -> List[float]:
    br = BitReader(data)
    if count == 0:
        return []
    prev = br.read_bits(64)
    out = [u64_to_float(prev)]
    prev_lead = 64
    for _ in range(count - 1):
        flag = br.read_bits(2)
        if flag == 0b00:
            prev_lead = 64
            out.append(u64_to_float(prev))
        elif flag == 0b01:
            q_idx = br.read_bits(3)
            q_lead = CHIMP_LEAD_TABLE[q_idx]
            center_bits = br.read_bits(6) + 1
            trail = 64 - q_lead - center_bits
            xor = br.read_bits(center_bits) << trail
            prev = prev ^ xor
            prev_lead = 64
            out.append(u64_to_float(prev))
        elif flag == 0b10:
            sig_bits = 64 - prev_lead
            xor = br.read_bits(sig_bits)
            prev = prev ^ xor
            out.append(u64_to_float(prev))
        else:
            q_idx = br.read_bits(3)
            q_lead = CHIMP_LEAD_TABLE[q_idx]
            sig_bits = 64 - q_lead
            xor = br.read_bits(sig_bits)
            prev = prev ^ xor
            prev_lead = q_lead
            out.append(u64_to_float(prev))
    return out


# ---- Delta-ZigZag-Varint (Quantized 1e-3, lossy reference) ----
def delta_varint_bits(values: List[float], scale: float = 1000.0) -> Tuple[int, float]:
    """Quantized fixed-point Delta-ZigZag-Varint (assumes |delta| < 2**63); returns (total_bits, max_abs_err)."""
    if not values:
        return 0, 0.0
    prev = int(round(values[0] * scale))
    max_err = abs(values[0] - prev / scale)
    total_bits = 64
    for v in values[1:]:
        cur = int(round(v * scale))
        max_err = max(max_err, abs(v - cur / scale))
        d = cur - prev
        zz = (d << 1) ^ (d >> 63)
        nbytes = 1
        while zz >= 0x80:
            zz >>= 7
            nbytes += 1
        total_bits += nbytes * 8
        prev = cur
    return total_bits, max_err


def generate_telemetry(n: int, seed: int) -> List[float]:
    """Realistic IoT/telemetry float64 series: 2-decimal sensor readings + smooth drift."""
    rng = random.Random(seed)
    vals = []
    temp = 22.50
    for i in range(n):
        r = rng.random()
        if r < 0.25:
            # Sensor steady reading
            vals.append(round(temp, 2))
        elif r < 0.96:
            temp += rng.choice([-0.05, -0.02, -0.01, 0.01, 0.02, 0.05])
            vals.append(round(temp, 2))
        else:
            # Occasional spike
            vals.append(round(temp + rng.uniform(-1.5, 1.5), 3))
    return vals


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if len(diffs) > 1 else 0.0
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0 if abs(mean_d) <= 1e-18 else math.copysign(float("inf"), mean_d), "deterministic": True, "significant_p05": abs(mean_d) > 1e-18}
    t_stat = mean_d / math.sqrt(var_d / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t_stat, "deterministic": False, "significant_p05": abs(t_stat) > 2.201}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    n_points = 4000
    seeds = list(range(401, 413))  # 12 seeds

    bpv: Dict[str, List[float]] = {"chimp": [], "gorilla": [], "delta_q1e3": [], "raw64": []}
    max_quant_err = 0.0
    for seed in seeds:
        series = generate_telemetry(n_points, seed)
        u_ref = [float_to_u64(v) for v in series]

        c_bytes, c_bits = chimp_compress(series)
        c_rec = chimp_decompress(c_bytes, n_points)
        assert [float_to_u64(v) for v in c_rec] == u_ref, "Chimp bit-exactness failed!"
        bpv["chimp"].append(c_bits / n_points)

        g_bytes, g_bits = gorilla_compress(series)
        g_rec = gorilla_decompress(g_bytes, n_points)
        assert [float_to_u64(v) for v in g_rec] == u_ref, "Gorilla bit-exactness failed!"
        bpv["gorilla"].append(g_bits / n_points)

        d_bits, d_err = delta_varint_bits(series, scale=1000.0)
        max_quant_err = max(max_quant_err, d_err)
        bpv["delta_q1e3"].append(d_bits / n_points)
        bpv["raw64"].append(64.0)

    summary = {
        k: {
            "bits_per_val_mean": round(statistics.mean(v), 3),
            "bits_per_val_std": round(statistics.stdev(v), 3),
            "compression_ratio": round(64.0 / statistics.mean(v), 3),
        }
        for k, v in bpv.items()
    }

    t_chimp_vs_gorilla = paired_t_df11(bpv["chimp"], bpv["gorilla"])
    t_chimp_vs_raw = paired_t_df11(bpv["chimp"], bpv["raw64"])
    t_chimp_vs_delta = paired_t_df11(bpv["chimp"], bpv["delta_q1e3"])

    beats_gorilla = t_chimp_vs_gorilla["significant_p05"] and t_chimp_vs_gorilla["mean_diff"] < 0
    beats_delta = t_chimp_vs_delta["significant_p05"] and t_chimp_vs_delta["mean_diff"] < 0
    if beats_gorilla and beats_delta:
        verdict = "成立"
    elif beats_gorilla:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    report = {
        "n_points": n_points,
        "seeds": seeds,
        "chimp_variant": "Chimp (N=1, single previous value, Liakos et al. VLDB 2022)",
        "lossless_bit_exact_verified": True,
        "delta_q1e3_max_quant_error": round(max_quant_err, 9),
        "summary": summary,
        "paired_t_tests_df11": {
            "chimp_vs_gorilla": t_chimp_vs_gorilla,
            "chimp_vs_raw64": t_chimp_vs_raw,
            "chimp_vs_delta_q1e3": t_chimp_vs_delta,
        },
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, ax = plt.subplots(figsize=(8.6, 4.6), dpi=140)
    labels = ["Chimp N=1\n(Lossless)", "Gorilla XOR\n(Lossless)", "Delta-Varint\n(Quantized 1e-3)", "Raw IEEE-754\n(64-bit)"]
    keys = ["chimp", "gorilla", "delta_q1e3", "raw64"]
    colors = ["#0284c7", "#8b5cf6", "#10b981", "#64748b"]
    means = [summary[k]["bits_per_val_mean"] for k in keys]
    stds = [summary[k]["bits_per_val_std"] for k in keys]
    yerr_low = [min(m, s) for m, s in zip(means, stds)]
    ax.bar(labels, means, yerr=[yerr_low, stds], capsize=5, color=colors, alpha=0.92)
    ymax = max(m + s for m, s in zip(means, stds)) * 1.18 + 3.0
    ax.set_ylim(0, ymax)
    for i, (m, s) in enumerate(zip(means, stds)):
        ax.text(i, m + s + ymax * 0.025, f"{m:.2f} b/v", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("Bits per Value (lower is better)")
    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    ax.set_title(f"P15 Float64 Time-Series Compression (N={n_points}, 12 Seeds, Verdict: {VERDICT_EN[verdict]})")
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png", bbox_inches="tight")
    plt.close()
    print(f"P15_DONE verdict={verdict} summary={json.dumps(summary)}")


if __name__ == "__main__":
    main()
