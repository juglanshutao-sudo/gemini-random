#!/usr/bin/env python3
"""P11 Exploratory R&D: Fibonacci (Zeckendorf) vs Elias Gamma/Delta vs LEB128 Varint."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5701, 5713))
N_SAMPLES = 12000
T_CRIT_DF11 = 2.201

# Precompute Fibonacci numbers F_1=1, F_2=2, F_3=3, F_4=5, ...
FIBS = [1, 2]
while FIBS[-1] < 10**9:
    FIBS.append(FIBS[-1] + FIBS[-2])


def fib_encode_int(n: int) -> str:
    assert n >= 1
    while FIBS[-1] <= n:
        FIBS.append(FIBS[-1] + FIBS[-2])
    # Find largest fib <= n
    idx = 0
    while idx + 1 < len(FIBS) and FIBS[idx + 1] <= n:
        idx += 1
    bits = ["0"] * (idx + 1)
    rem = n
    for i in range(idx, -1, -1):
        if FIBS[i] <= rem:
            bits[i] = "1"
            rem -= FIBS[i]
    return "".join(bits) + "1"


def fib_decode_stream(bitstr: str) -> List[int]:
    out: List[int] = []
    i = 0
    L = len(bitstr)
    while i < L:
        val = 0
        pos = 0
        prev_one = False
        while i < L:
            b = bitstr[i]
            i += 1
            if b == "1":
                if prev_one:
                    out.append(val)
                    break
                while pos >= len(FIBS):
                    FIBS.append(FIBS[-1] + FIBS[-2])
                val += FIBS[pos]
                prev_one = True
            else:
                prev_one = False
            pos += 1
    return out


def elias_gamma_encode_int(n: int) -> str:
    assert n >= 1
    b = bin(n)[2:]
    return "0" * (len(b) - 1) + b


def elias_gamma_decode_stream(bitstr: str) -> List[int]:
    out: List[int] = []
    i = 0
    L = len(bitstr)
    while i < L:
        z = 0
        while bitstr[i] == "0":
            z += 1
            i += 1
        out.append(int(bitstr[i:i + z + 1], 2))
        i += z + 1
    return out


def elias_delta_encode_int(n: int) -> str:
    assert n >= 1
    b = bin(n)[2:]
    return elias_gamma_encode_int(len(b)) + b[1:]


def elias_delta_decode_stream(bitstr: str) -> List[int]:
    out: List[int] = []
    i = 0
    L = len(bitstr)
    while i < L:
        z = 0
        while bitstr[i] == "0":
            z += 1
            i += 1
        length = int(bitstr[i:i + z + 1], 2)
        i += z + 1
        rem = length - 1
        val = (1 << rem) | (int(bitstr[i:i + rem], 2) if rem > 0 else 0)
        i += rem
        out.append(val)
    return out


def varint_encode_stream(nums: List[int]) -> bytes:
    out = bytearray()
    for n in nums:
        x = n
        while x >= 0x80:
            out.append((x & 0x7F) | 0x80)
            x >>= 7
        out.append(x)
    return bytes(out)


def varint_decode_stream(data: bytes) -> List[int]:
    out: List[int] = []
    val = 0
    shift = 0
    for b in data:
        val |= (b & 0x7F) << shift
        if b < 0x80:
            out.append(val)
            val = 0
            shift = 0
        else:
            shift += 7
    return out


def gen_dataset(regime: str, seed: int, n: int) -> List[int]:
    rng = random.Random(seed)
    if regime == "Zipf-1.5":
        # Inverse transform approximation for Zipf(s=1.5) over 1..10000
        return [max(1, min(10000, int((1.0 - rng.random()) ** (-2.0) + 0.0))) for _ in range(n)]
    if regime == "Geometric-p0.05":
        p = 0.05
        return [max(1, int(math.floor(math.log(1.0 - rng.random()) / math.log(1.0 - p))) + 1) for _ in range(n)]
    if regime == "LogUniform-1e6":
        return [max(1, int(round(10 ** (rng.random() * 6.0)))) for _ in range(n)]
    raise ValueError(regime)


def paired_t(a: List[float], b: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(math.sqrt(max(0.0, var_d)), 4),
        "t_stat": round(t_stat, 3),
        "significant": abs(t_stat) > T_CRIT_DF11,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["Zipf-1.5", "Geometric-p0.05", "LogUniform-1e6"]
    codecs = ["Fibonacci", "Elias-Gamma", "Elias-Delta", "LEB128-Varint"]
    results: Dict[str, Dict[str, List[float]]] = {r: {c: [] for c in codecs} for r in regimes}

    for r in regimes:
        for seed in SEEDS:
            data = gen_dataset(r, seed, N_SAMPLES)
            fb = "".join(fib_encode_int(x) for x in data)
            assert fib_decode_stream(fb) == data, "Fibonacci lossless check failed"
            results[r]["Fibonacci"].append(len(fb) / N_SAMPLES)

            eg = "".join(elias_gamma_encode_int(x) for x in data)
            assert elias_gamma_decode_stream(eg) == data, "Elias-Gamma lossless check failed"
            results[r]["Elias-Gamma"].append(len(eg) / N_SAMPLES)

            ed = "".join(elias_delta_encode_int(x) for x in data)
            assert elias_delta_decode_stream(ed) == data, "Elias-Delta lossless check failed"
            results[r]["Elias-Delta"].append(len(ed) / N_SAMPLES)

            vb = varint_encode_stream(data)
            assert varint_decode_stream(vb) == data, "Varint lossless check failed"
            results[r]["LEB128-Varint"].append((len(vb) * 8) / N_SAMPLES)

    summary = {}
    for r in regimes:
        summary[r] = {
            "means_bits_per_int": {
                c: round(sum(results[r][c]) / len(SEEDS), 4) for c in codecs
            },
            "stds_bits_per_int": {
                c: round(math.sqrt(sum((v - sum(results[r][c]) / len(SEEDS)) ** 2 for v in results[r][c]) / (len(SEEDS) - 1)), 4)
                for c in codecs
            },
            "tests": {
                "Fib_vs_Gamma": paired_t(results[r]["Fibonacci"], results[r]["Elias-Gamma"]),
                "Fib_vs_Delta": paired_t(results[r]["Fibonacci"], results[r]["Elias-Delta"]),
                "Fib_vs_Varint": paired_t(results[r]["Fibonacci"], results[r]["LEB128-Varint"]),
            },
        }

    # Evaluate hypothesis
    h_zipf_vs_gamma = summary["Zipf-1.5"]["tests"]["Fib_vs_Gamma"]["mean_diff"] < 0 and summary["Zipf-1.5"]["tests"]["Fib_vs_Gamma"]["significant"]
    h_zipf_vs_varint = summary["Zipf-1.5"]["tests"]["Fib_vs_Varint"]["mean_diff"] < 0 and summary["Zipf-1.5"]["tests"]["Fib_vs_Varint"]["significant"]
    h_geo_vs_gamma = summary["Geometric-p0.05"]["tests"]["Fib_vs_Gamma"]["mean_diff"] < 0 and summary["Geometric-p0.05"]["tests"]["Fib_vs_Gamma"]["significant"]
    h_geo_vs_varint = summary["Geometric-p0.05"]["tests"]["Fib_vs_Varint"]["mean_diff"] < 0 and summary["Geometric-p0.05"]["tests"]["Fib_vs_Varint"]["significant"]
    h_log_delta_wins = summary["LogUniform-1e6"]["tests"]["Fib_vs_Delta"]["mean_diff"] > 0 and summary["LogUniform-1e6"]["tests"]["Fib_vs_Delta"]["significant"]

    if h_zipf_vs_gamma and h_zipf_vs_varint and h_geo_vs_gamma and h_geo_vs_varint and h_log_delta_wins:
        verdict = "成立"
    elif (h_geo_vs_gamma and h_log_delta_wins) or (h_zipf_vs_varint and h_log_delta_wins):
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    payload = {
        "seeds": SEEDS,
        "n_samples_per_seed": N_SAMPLES,
        "t_crit_df11_alpha005": T_CRIT_DF11,
        "checks": {
            "zipf_fib_beats_gamma": h_zipf_vs_gamma,
            "zipf_fib_beats_varint": h_zipf_vs_varint,
            "geo_fib_beats_gamma": h_geo_vs_gamma,
            "geo_fib_beats_varint": h_geo_vs_varint,
            "loguniform_delta_beats_fib": h_log_delta_wins,
        },
        "verdict": verdict,
        "summary": summary,
    }
    (out_dir / "benchmark_results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=140)
    x = list(range(len(regimes)))
    w = 0.19
    colors = ["#2563eb", "#f59e0b", "#10b981", "#ef4444"]
    for i, c in enumerate(codecs):
        means = [summary[r]["means_bits_per_int"][c] for r in regimes]
        stds = [summary[r]["stds_bits_per_int"][c] for r in regimes]
        offsets = [xi + (i - 1.5) * w for xi in x]
        bars = ax.bar(offsets, means, width=w, yerr=stds, capsize=3, label=c, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
        for b, m in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, m + 0.35, f"{m:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(regimes, fontsize=10)
    ax.set_ylabel("Average Bits per Integer (Lower is Better)", fontsize=10)
    ax.set_title("Universal Integer Coding: Fibonacci vs Elias Gamma/Delta vs LEB128 (12 Seeds, N=12,000)", fontsize=11, fontweight="bold")
    ax.set_ylim(0, max(summary[r]["means_bits_per_int"][c] for r in regimes for c in codecs) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.legend(frameon=True, loc="upper left")
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png")
    plt.close()
    print(f"P11 DONE | verdict={verdict} | checks={payload['checks']}")
    for r in regimes:
        print(f"  {r}: {summary[r]['means_bits_per_int']}")


if __name__ == "__main__":
    main()
