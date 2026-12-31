#!/usr/bin/env python3
"""Exploratory R&D (P11): Exp-Golomb (k=0, k=2) vs Elias Delta & LEB128 Varint."""
from __future__ import annotations
import json, math, random
from pathlib import Path
from typing import Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [101 + i * 17 for i in range(12)]
N_SAMPLES = 4000
T_CRIT_DF11 = 2.201

def encode_exp_golomb(x: int, k: int = 0) -> str:
    if x < 1:
        raise ValueError("x must be >= 1")
    n = x - 1
    m = (n >> k) + 1
    q = m.bit_length() - 1
    prefix = "0" * q + bin(m)[2:]
    rem = bin(n & ((1 << k) - 1))[2:].zfill(k) if k > 0 else ""
    return prefix + rem

def decode_exp_golomb(bits: str, pos: int, k: int = 0) -> Tuple[int, int]:
    n_bits = len(bits)
    q = 0
    while pos + q < n_bits and bits[pos + q] == "0":
        q += 1
    if pos + 2 * q + 1 + k > n_bits:
        raise ValueError("truncated bitstream in decode_exp_golomb")
    m = int(bits[pos + q : pos + 2 * q + 1], 2)
    pos += 2 * q + 1
    rem = int(bits[pos : pos + k], 2) if k > 0 else 0
    pos += k
    n = ((m - 1) << k) | rem
    return n + 1, pos

def encode_elias_delta(x: int) -> str:
    if x < 1:
        raise ValueError("x must be >= 1")
    L = x.bit_length()
    return encode_exp_golomb(L, k=0) + bin(x)[3:]

def decode_elias_delta(bits: str, pos: int) -> Tuple[int, int]:
    L, pos = decode_exp_golomb(bits, pos, k=0)
    if L == 1:
        return 1, pos
    if pos + L - 1 > len(bits):
        raise ValueError("truncated bitstream in decode_elias_delta")
    rem = int(bits[pos : pos + L - 1], 2)
    return (1 << (L - 1)) | rem, pos + L - 1

def encode_varint_leb128(x: int) -> bytes:
    if x < 1:
        raise ValueError("x must be >= 1")
    v = x
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)

def decode_varint_leb128(buf: bytes, pos: int) -> Tuple[int, int]:
    val = 0
    shift = 0
    while True:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7

def gen_regime(regime: str, seed: int) -> List[int]:
    rng = random.Random(seed)
    if regime == "small_geometric":
        out = []
        for _ in range(N_SAMPLES):
            u = max(1e-12, rng.random())
            out.append(1 + int(math.floor(math.log(u) / math.log(0.5))))
        return out
    if regime == "medium_shifted":
        # Approximate Poisson(lambda=40) + 1 via Knuth/Gaussian clamp
        out = []
        for _ in range(N_SAMPLES):
            v = int(round(rng.gauss(40.0, math.sqrt(40.0))))
            out.append(max(1, v + 1))
        return out
    if regime == "heavy_tail_zipf":
        # Inverse-CDF Pareto/Zipf heavy tail (alpha=1.4)
        out = []
        for _ in range(N_SAMPLES):
            u = max(1e-9, rng.random())
            v = int(round(u ** (-1.0 / 1.4)))
            out.append(min(1_000_000, max(1, v)))
        return out
    raise ValueError(regime)

def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 6),
        "t_stat": round(t_stat, 4),
        "significant": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }

def run() -> None:
    regimes = ["small_geometric", "medium_shifted", "heavy_tail_zipf"]
    methods = ["EG0_Gamma", "EG2", "Elias_Delta", "LEB128_Varint"]
    raw: Dict[str, Dict[str, List[float]]] = {r: {m: [] for m in methods} for r in regimes}

    # Round-trip correctness verification on first 200 values of seed 101
    for r in regimes:
        sample = gen_regime(r, SEEDS[0])[:200]
        b0 = "".join(encode_exp_golomb(x, 0) for x in sample)
        pos = 0
        for x in sample:
            dx, pos = decode_exp_golomb(b0, pos, 0)
            assert dx == x
        b2 = "".join(encode_exp_golomb(x, 2) for x in sample)
        pos = 0
        for x in sample:
            dx, pos = decode_exp_golomb(b2, pos, 2)
            assert dx == x
        bd = "".join(encode_elias_delta(x) for x in sample)
        pos = 0
        for x in sample:
            dx, pos = decode_elias_delta(bd, pos)
            assert dx == x
        bv = b"".join(encode_varint_leb128(x) for x in sample)
        pos = 0
        for x in sample:
            dx, pos = decode_varint_leb128(bv, pos)
            assert dx == x

    for r in regimes:
        for s in SEEDS:
            xs = gen_regime(r, s)
            raw[r]["EG0_Gamma"].append(sum(len(encode_exp_golomb(x, 0)) for x in xs) / N_SAMPLES)
            raw[r]["EG2"].append(sum(len(encode_exp_golomb(x, 2)) for x in xs) / N_SAMPLES)
            raw[r]["Elias_Delta"].append(sum(len(encode_elias_delta(x)) for x in xs) / N_SAMPLES)
            raw[r]["LEB128_Varint"].append(sum(len(encode_varint_leb128(x)) * 8 for x in xs) / N_SAMPLES)

    summary = {}
    eg2_wins = 0
    for r in regimes:
        stats = {}
        for m in methods:
            vals = raw[r][m]
            mu = sum(vals) / len(vals)
            sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
            stats[m] = {"mean_bits_per_int": round(mu, 4), "std": round(sd, 4)}
        tests = {
            "EG2_vs_EG0_Gamma": paired_t_df11(raw[r]["EG2"], raw[r]["EG0_Gamma"]),
            "EG2_vs_Elias_Delta": paired_t_df11(raw[r]["EG2"], raw[r]["Elias_Delta"]),
            "EG2_vs_LEB128_Varint": paired_t_df11(raw[r]["EG2"], raw[r]["LEB128_Varint"]),
        }
        best = min(methods, key=lambda m: stats[m]["mean_bits_per_int"])
        if best == "EG2" and all(t["significant"] and t["mean_diff"] < 0 for t in tests.values()):
            eg2_wins += 1
        summary[r] = {"stats": stats, "paired_t_tests": tests, "best_method": best}

    if eg2_wins == 3:
        verdict = "成立"
    elif eg2_wins >= 1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    out = {
        "project": "exp-golomb-vs-elias-gamma-delta-varint-lab--gem59e2--p11",
        "hypothesis": "Exp-Golomb (k=2) achieves strictly lower bits/int than Exp-Golomb (k=0 / Elias Gamma), Elias Delta, and LEB128 Varint across small geometric, medium shifted, and heavy-tail Zipf streams.",
        "seeds": SEEDS,
        "n_samples_per_seed": N_SAMPLES,
        "t_crit_df11_alpha005": T_CRIT_DF11,
        "official_verdict": verdict,
        "eg2_strict_wins_out_of_3": eg2_wins,
        "regimes": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6), dpi=150)
    colors = ["#2563eb", "#16a34a", "#d97706", "#7c3aed"]
    titles = {"small_geometric": "Small Geometric (p=0.5)", "medium_shifted": "Medium Shifted (mu=41)", "heavy_tail_zipf": "Heavy-Tail Zipf (a=1.4)"}
    for ax, r in zip(axes, regimes):
        means = [summary[r]["stats"][m]["mean_bits_per_int"] for m in methods]
        stds = [summary[r]["stats"][m]["std"] for m in methods]
        bars = ax.bar(range(len(methods)), means, yerr=stds, capsize=4, color=colors, width=0.6)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.24)
        for i, (b, m, s) in enumerate(zip(bars, means, stds)):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_xticks(range(len(methods)))
        ax.set_xticklabels(["EG0\n(Gamma)", "EG2", "Elias\nDelta", "LEB128\nVarint"], fontsize=8.5)
        ax.set_title(titles[r], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Bits / Integer (lower is better)", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P11: Exp-Golomb (k=2) vs Universal Integer Codes (12 seeds, N={N_SAMPLES}) | Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"))
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict}, eg2_wins={eg2_wins}/3, best={[summary[r]['best_method'] for r in regimes]}")

if __name__ == "__main__":
    run()
