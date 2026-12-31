#!/usr/bin/env python3
"""Batch 62 P13 Exploratory R&D: Fibonacci (Zeckendorf) Coding vs Elias Gamma / Delta / LEB128 Varint.

12-seed lossless universal integer coding benchmark comparing bits-per-integer (BPI)
across Regime A (Skewed Small Integers, Zipf/Pareto) and Regime B (Large Uniform [10^4, 10^6]).
"""

from __future__ import annotations

import json
import math
import random
import statistics
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [202601 + i for i in range(12)]
T_CRIT_DF11 = 2.201

# Precompute Fibonacci numbers F_2=1, F_3=2, F_4=3, ... up to > 10^9
FIBS: List[int] = [1, 2]
while FIBS[-1] < 2_000_000_000:
    FIBS.append(FIBS[-1] + FIBS[-2])


def paired_t_df11(xs: List[float], ys: List[float]) -> Dict[str, float | bool]:
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": mean_d,
        "std_diff": math.sqrt(max(0.0, var_d)),
        "t_stat": t_stat,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
    }


def fib_encode(nums: List[int]) -> str:
    out: List[str] = []
    for n in nums:
        assert n >= 1
        while FIBS[-1] <= n:
            FIBS.append(FIBS[-1] + FIBS[-2])
        # Find largest Fib <= n
        idx = 0
        while idx + 1 < len(FIBS) and FIBS[idx + 1] <= n:
            idx += 1
        bits = ["0"] * (idx + 1)
        rem = n
        while idx >= 0:
            if FIBS[idx] <= rem:
                bits[idx] = "1"
                rem -= FIBS[idx]
                idx -= 2
            else:
                idx -= 1
        bits.append("1")
        out.append("".join(bits))
    return "".join(out)


def fib_decode(bitstr: str) -> List[int]:
    res: List[int] = []
    val = 0
    pos = 0
    prev_one = False
    for ch in bitstr:
        if ch == "1":
            if prev_one:
                res.append(val)
                val = 0
                pos = 0
                prev_one = False
            else:
                val += FIBS[pos]
                pos += 1
                prev_one = True
        else:
            pos += 1
            prev_one = False
    return res


def gamma_encode(nums: List[int]) -> str:
    out: List[str] = []
    for n in nums:
        b = bin(n)[2:]
        out.append("0" * (len(b) - 1) + b)
    return "".join(out)


def gamma_decode(bitstr: str) -> List[int]:
    res: List[int] = []
    i = 0
    L = len(bitstr)
    while i < L:
        z = 0
        while bitstr[i] == "0":
            z += 1
            i += 1
        res.append(int(bitstr[i : i + z + 1], 2))
        i += z + 1
    return res


def delta_encode(nums: List[int]) -> str:
    out: List[str] = []
    for n in nums:
        b = bin(n)[2:]
        lb = len(b)
        lb_bin = bin(lb)[2:]
        out.append("0" * (len(lb_bin) - 1) + lb_bin + b[1:])
    return "".join(out)


def delta_decode(bitstr: str) -> List[int]:
    res: List[int] = []
    i = 0
    L = len(bitstr)
    while i < L:
        z = 0
        while bitstr[i] == "0":
            z += 1
            i += 1
        lb = int(bitstr[i : i + z + 1], 2)
        i += z + 1
        rem_len = lb - 1
        val = (1 << rem_len) | (int(bitstr[i : i + rem_len], 2) if rem_len > 0 else 0)
        i += rem_len
        res.append(val)
    return res


def leb128_encode(nums: List[int]) -> bytearray:
    out = bytearray()
    for n in nums:
        v = n
        while True:
            byte = v & 0x7F
            v >>= 7
            if v:
                out.append(byte | 0x80)
            else:
                out.append(byte)
                break
    return out


def leb128_decode(data: bytearray) -> List[int]:
    res: List[int] = []
    val = 0
    shift = 0
    for b in data:
        val |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            res.append(val)
            val = 0
            shift = 0
        else:
            shift += 7
    return res


def run_regime(kind: str, count: int = 5000) -> Dict[str, Dict[str, List[float]]]:
    names = ["Fibonacci", "EliasGamma", "EliasDelta", "LEB128"]
    metrics: Dict[str, Dict[str, List[float]]] = {n: {"bpi": [], "ms": []} for n in names}

    for seed in SEEDS:
        rng = random.Random(seed)
        if kind == "skewed":
            # Heavy-tailed small-to-medium positive integers (Pareto alpha=1.35)
            nums = [min(1_000_000, max(1, int(rng.paretovariate(1.35)))) for _ in range(count)]
        else:
            nums = [rng.randint(10_000, 1_000_000) for _ in range(count)]

        for name, enc, dec, is_bytes in [
            ("Fibonacci", fib_encode, fib_decode, False),
            ("EliasGamma", gamma_encode, gamma_decode, False),
            ("EliasDelta", delta_encode, delta_decode, False),
            ("LEB128", leb128_encode, leb128_decode, True),
        ]:
            t0 = time.perf_counter()
            encoded = enc(nums)
            decoded = dec(encoded)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            assert decoded == nums, f"Round-trip mismatch in {name} (seed={seed})"
            total_bits = len(encoded) * 8 if is_bytes else len(encoded)
            metrics[name]["bpi"].append(total_bits / count)
            metrics[name]["ms"].append(elapsed_ms)

    return metrics


def summarize(metrics: Dict[str, Dict[str, List[float]]]) -> Dict[str, Dict[str, float]]:
    return {
        name: {
            "bpi_mean": statistics.mean(d["bpi"]),
            "bpi_std": statistics.stdev(d["bpi"]),
            "ms_mean": statistics.mean(d["ms"]),
            "ms_std": statistics.stdev(d["ms"]),
        }
        for name, d in metrics.items()
    }


def make_plot(skew_s: Dict[str, Dict[str, float]], unif_s: Dict[str, Dict[str, float]], out_path: Path) -> None:
    names = ["Fibonacci", "EliasGamma", "EliasDelta", "LEB128"]
    colors = ["#2563eb", "#059669", "#7c3aed", "#d97706"]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=150)

    for ax, summ, title in [
        (axes[0], skew_s, "Regime A: Heavy-Tailed Skewed (Pareto α=1.35)"),
        (axes[1], unif_s, "Regime B: Large Uniform [10⁴, 10⁶]"),
    ]:
        means = [summ[n]["bpi_mean"] for n in names]
        stds = [summ[n]["bpi_std"] for n in names]
        bars = ax.bar(names, means, yerr=stds, capsize=5, color=colors, edgecolor="#0f172a", linewidth=0.7)
        ymax = max(m + s for m, s in zip(means, stds)) * 1.25
        ax.set_ylim(0, ymax)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_ylabel("Bits per Integer (mean ± SD, 12 seeds)", fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for bar, m, s in zip(bars, means, stds):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                m + s + ymax * 0.025,
                f"{m:.2f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    fig.suptitle("Batch 62 P13: Fibonacci Coding vs Elias Gamma / Delta / LEB128 (Lossless Round-Trip)", fontsize=12.2, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    skew_m = run_regime("skewed", count=5000)
    unif_m = run_regime("uniform", count=5000)
    skew_s = summarize(skew_m)
    unif_s = summarize(unif_m)

    t_skew_vs_leb = paired_t_df11(skew_m["LEB128"]["bpi"], skew_m["Fibonacci"]["bpi"])
    t_skew_vs_delta = paired_t_df11(skew_m["EliasDelta"]["bpi"], skew_m["Fibonacci"]["bpi"])
    t_unif_delta_vs_fib = paired_t_df11(unif_m["Fibonacci"]["bpi"], unif_m["EliasDelta"]["bpi"])

    fib_wins_skew_leb = skew_s["Fibonacci"]["bpi_mean"] < skew_s["LEB128"]["bpi_mean"] and t_skew_vs_leb["significant_p05"]
    delta_wins_unif = unif_s["EliasDelta"]["bpi_mean"] < unif_s["Fibonacci"]["bpi_mean"] and t_unif_delta_vs_fib["significant_p05"]

    fib_beats_delta_skew = skew_s["Fibonacci"]["bpi_mean"] < skew_s["EliasDelta"]["bpi_mean"]
    if fib_wins_skew_leb and fib_beats_delta_skew and delta_wins_unif:
        verdict = "有条件成立"
        verdict_note = (
            f"在重尾小整数流中 Fibonacci（{skew_s['Fibonacci']['bpi_mean']:.2f} bpi）同时优于 LEB128 与 Elias Delta，"
            f"但在大均匀整数上劣于 Elias Delta（{unif_s['EliasDelta']['bpi_mean']:.2f} bpi）。"
        )
    elif fib_wins_skew_leb:
        verdict = "部分成立"
        verdict_note = (
            f"在重尾小整数流（Pareto α=1.35）中，Fibonacci 编码均值 {skew_s['Fibonacci']['bpi_mean']:.2f} bpi，"
            f"显著优于字节对齐的 LEB128（{skew_s['LEB128']['bpi_mean']:.2f} bpi, t={t_skew_vs_leb['t_stat']:.2f}, 节省 {(1 - skew_s['Fibonacci']['bpi_mean']/skew_s['LEB128']['bpi_mean'])*100:.1f}% 比特）并具备 11 自同步抗错特性，"
            f"但略逊于 Elias Gamma（{skew_s['EliasGamma']['bpi_mean']:.2f} bpi）与 Elias Delta（{skew_s['EliasDelta']['bpi_mean']:.2f} bpi, t={t_skew_vs_delta['t_stat']:.2f}）；"
            f"在大均匀整数 [10^4,10^6] 上，Fibonacci（{unif_s['Fibonacci']['bpi_mean']:.2f} bpi）优于 Elias Gamma（{unif_s['EliasGamma']['bpi_mean']:.2f} bpi），"
            f"但受限渐近码率 log_φ(2)≈1.44 仍劣于 Elias Delta（{unif_s['EliasDelta']['bpi_mean']:.2f} bpi, t={t_unif_delta_vs_fib['t_stat']:.2f}）与 LEB128（{unif_s['LEB128']['bpi_mean']:.2f} bpi）。"
        )
    else:
        verdict = "已否证"
        verdict_note = "Fibonacci 编码在两个分布下均未显著优于 LEB128。"

    report = {
        "seeds": SEEDS,
        "skewed_pareto": skew_s,
        "large_uniform": unif_s,
        "paired_t_skew_leb128_minus_fib": t_skew_vs_leb,
        "paired_t_skew_delta_minus_fib": t_skew_vs_delta,
        "paired_t_unif_fib_minus_delta": t_unif_delta_vs_fib,
        "verdict": verdict,
        "verdict_note": verdict_note,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(skew_s, unif_s, out_dir / "benchmark_plot.png")
    print(
        f"P13 DONE | Verdict={verdict} | Skew(Fib={skew_s['Fibonacci']['bpi_mean']:.2f}, Delta={skew_s['EliasDelta']['bpi_mean']:.2f}, LEB={skew_s['LEB128']['bpi_mean']:.2f}) | "
        f"Unif(Fib={unif_s['Fibonacci']['bpi_mean']:.2f}, Delta={unif_s['EliasDelta']['bpi_mean']:.2f})"
    )


if __name__ == "__main__":
    main()
