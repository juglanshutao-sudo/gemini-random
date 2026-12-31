#!/usr/bin/env python3
"""
Exploratory R&D Lab (P15): Levenshtein Universal Code vs Elias Gamma, Elias Delta & Fibonacci Code
12-seed reproducible benchmark evaluating bits/integer (with 100% lossless round-trip verification)
across three positive-integer distributions (x >= 1):
  1. small_geometric (p=0.50)
  2. zipf_heavy_tail (discrete Pareto tail index alpha=1.4, PDF ~ x^-2.4, x in [1, 10^6])
  3. large_uniform (x in [2^16, 2^24))
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


T_CRIT_DF11 = 2.201
SEEDS = [6761 + i for i in range(12)]
N = 4000


def _check_pos(x: int) -> None:
    if x < 1:
        raise ValueError(f"Universal codes require positive integers x >= 1, got {x}")


# 1. Levenshtein Universal Code (1968) on non-negative n = x - 1
def levenshtein_encode_int(x: int) -> str:
    _check_pos(x)
    n = x - 1
    if n == 0:
        return "0"
    parts: List[str] = []
    c = 1
    while True:
        b = bin(n)[3:]  # binary without leading '1'
        parts.append(b)
        m = len(b)
        if m == 0:
            break
        n = m
        c += 1
    parts.reverse()
    return ("1" * c) + "0" + "".join(parts)


def levenshtein_decode_stream(bits: str, count: int) -> List[int]:
    out: List[int] = []
    pos = 0
    for _ in range(count):
        c = 0
        while bits[pos] == "1":
            c += 1
            pos += 1
        pos += 1  # skip '0'
        if c == 0:
            out.append(1)
            continue
        n = 1
        for _ in range(c - 1):
            rem = bits[pos:pos + n]
            pos += n
            n = int("1" + rem, 2)
        out.append(n + 1)
    assert pos == len(bits), f"Trailing bits in Levenshtein decode: {pos} != {len(bits)}"
    return out


# 2. Elias Gamma (1975)
def elias_gamma_encode_int(x: int) -> str:
    _check_pos(x)
    b = bin(x)[2:]
    return ("0" * (len(b) - 1)) + b


def elias_gamma_decode_stream(bits: str, count: int) -> List[int]:
    out: List[int] = []
    pos = 0
    for _ in range(count):
        z = 0
        while bits[pos] == "0":
            z += 1
            pos += 1
        val = int(bits[pos:pos + z + 1], 2)
        pos += z + 1
        out.append(val)
    assert pos == len(bits)
    return out


# 3. Elias Delta (1975)
def elias_delta_encode_int(x: int) -> str:
    _check_pos(x)
    b = bin(x)[2:]
    return elias_gamma_encode_int(len(b)) + b[1:]


def elias_delta_decode_stream(bits: str, count: int) -> List[int]:
    out: List[int] = []
    pos = 0
    for _ in range(count):
        z = 0
        while bits[pos] == "0":
            z += 1
            pos += 1
        L = int(bits[pos:pos + z + 1], 2)
        pos += z + 1
        rem = bits[pos:pos + L - 1]
        pos += L - 1
        out.append(int("1" + rem, 2))
    assert pos == len(bits)
    return out


# 4. Fibonacci (Zeckendorf) Code (Fraenkel & Klein 1996)
_FIBS = [1, 2]
while _FIBS[-1] < (1 << 32):
    _FIBS.append(_FIBS[-1] + _FIBS[-2])


def fibonacci_encode_int(x: int) -> str:
    _check_pos(x)
    while _FIBS[-1] <= x:
        _FIBS.append(_FIBS[-1] + _FIBS[-2])
    # Find largest fib <= x
    idx = 0
    while _FIBS[idx + 1] <= x:
        idx += 1
    bits = ["0"] * (idx + 1)
    rem = x
    for i in range(idx, -1, -1):
        if _FIBS[i] <= rem:
            bits[i] = "1"
            rem -= _FIBS[i]
    return "".join(bits) + "1"


def fibonacci_decode_stream(bits: str, count: int) -> List[int]:
    out: List[int] = []
    pos = 0
    n_b = len(bits)
    for _ in range(count):
        val = 0
        i = 0
        prev_one = False
        terminated = False
        while pos < n_b:
            bit = bits[pos]
            pos += 1
            if bit == "1":
                if prev_one:
                    terminated = True
                    break
                while i >= len(_FIBS):
                    _FIBS.append(_FIBS[-1] + _FIBS[-2])
                val += _FIBS[i]
                prev_one = True
            else:
                prev_one = False
            i += 1
        if not terminated:
            raise ValueError("Truncated Fibonacci bitstream: missing '11' terminator")
        out.append(val)
    assert pos == n_b
    return out


def generate_regime(regime: str, n: int, rng: random.Random) -> List[int]:
    if regime == "small_geometric":
        # Geometric(p=0.50) on {1, 2, 3, ...}
        out = []
        for _ in range(n):
            k = 1
            while rng.random() >= 0.5:
                k += 1
            out.append(k)
        return out
    if regime == "zipf_heavy_tail":
        # Pareto-like Zipf(s=1.4) truncated to [1, 10^6]
        out = []
        for _ in range(n):
            u = max(1e-12, rng.random())
            val = int(u ** (-1.0 / 1.4))
            out.append(min(1_000_000, max(1, val)))
        return out
    if regime == "large_uniform":
        return [rng.randint(1 << 16, (1 << 24) - 1) for _ in range(n)]
    raise ValueError(regime)


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
        return {"mean_diff": round(mean_d, 4), "t_stat": round(t_stat, 3), "significant": abs(mean_d) > 1e-18, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": round(mean_d, 4), "t_stat": round(t_stat, 3), "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}


def main() -> None:
    regimes = ["small_geometric", "zipf_heavy_tail", "large_uniform"]
    codecs = {
        "Levenshtein": (levenshtein_encode_int, levenshtein_decode_stream),
        "EliasGamma": (elias_gamma_encode_int, elias_gamma_decode_stream),
        "EliasDelta": (elias_delta_encode_int, elias_delta_decode_stream),
        "Fibonacci": (fibonacci_encode_int, fibonacci_decode_stream),
    }
    raw: Dict[str, Dict[str, List[float]]] = {r: {k: [] for k in codecs} for r in regimes}

    # Domain guard test
    for enc, _ in codecs.values():
        try:
            enc(0)
            raise AssertionError("Expected ValueError for x=0")
        except ValueError:
            pass

    for regime in regimes:
        for seed in SEEDS:
            rng = random.Random(seed)
            seq = generate_regime(regime, N, rng)
            for name, (enc, dec) in codecs.items():
                bitstream = "".join(enc(x) for x in seq)
                decoded = dec(bitstream, len(seq))
                assert decoded == seq, f"Lossless round-trip failed for {name} on {regime} seed={seed}"
                raw[regime][name].append(len(bitstream) / len(seq))

    summary = {}
    for regime in regimes:
        means = {k: round(sum(v) / len(v), 3) for k, v in raw[regime].items()}
        stds = {k: round(math.sqrt(sum((x - means[k]) ** 2 for x in v) / (len(v) - 1)), 3) for k, v in raw[regime].items()}
        tests = {
            f"Levenshtein_vs_{b}": paired_t_df11(raw[regime]["Levenshtein"], raw[regime][b])
            for b in ("EliasGamma", "EliasDelta", "Fibonacci")
        }
        summary[regime] = {"mean_bpi": means, "std_bpi": stds, "paired_t_tests": tests}

    beats_gamma_large = (
        summary["large_uniform"]["paired_t_tests"]["Levenshtein_vs_EliasGamma"]["mean_diff"] < 0
        and summary["large_uniform"]["paired_t_tests"]["Levenshtein_vs_EliasGamma"]["significant"]
    )
    beats_fib_large = (
        summary["large_uniform"]["paired_t_tests"]["Levenshtein_vs_Fibonacci"]["mean_diff"] < 0
        and summary["large_uniform"]["paired_t_tests"]["Levenshtein_vs_Fibonacci"]["significant"]
    )
    delta_tighter_large = summary["large_uniform"]["mean_bpi"]["EliasDelta"] < summary["large_uniform"]["mean_bpi"]["Levenshtein"]
    verdict = "有条件成立" if (beats_gamma_large and beats_fib_large and delta_tighter_large) else "部分成立"

    out_dir = Path(__file__).resolve().parent
    result = {
        "project": "levenshtein-code-vs-elias-gamma-delta-fib-lab--gem67p1--p15",
        "n": N,
        "seeds": SEEDS,
        "df": 11,
        "t_crit_alpha05": T_CRIT_DF11,
        "verdict": verdict,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6), dpi=140)
    colors = ["#2563eb", "#16a34a", "#f59e0b", "#dc2626"]
    titles = {
        "small_geometric": "Small Geometric (p=0.50)\nBits / Integer",
        "zipf_heavy_tail": "Heavy-Tail Zipf (s=1.4)\nBits / Integer",
        "large_uniform": "Large Uniform [2^16, 2^24)\nBits / Integer",
    }
    names = list(codecs.keys())
    for ax, regime in zip(axes, regimes):
        vals = [summary[regime]["mean_bpi"][k] for k in names]
        errs = [summary[regime]["std_bpi"][k] for k in names]
        bars = ax.bar(names, vals, yerr=errs, capsize=4, color=colors, edgecolor="#1e293b", linewidth=0.7)
        ax.set_title(titles[regime], fontsize=10, fontweight="bold", pad=10)
        ax.set_ylabel("Mean Bits / Integer", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_ylim(0, max(vals) * 1.24)
        ax.tick_params(axis="x", labelsize=8.5)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2.0, v + max(vals) * 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8)

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"Levenshtein Universal Code vs Elias Gamma / Delta / Fibonacci (N={N}, 12 seeds) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P15 PASS | verdict={verdict}")
    for r in regimes:
        print(f"  {r}: {summary[r]['mean_bpi']}")


if __name__ == "__main__":
    main()
