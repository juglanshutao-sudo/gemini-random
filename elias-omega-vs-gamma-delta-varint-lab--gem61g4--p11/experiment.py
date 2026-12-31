#!/usr/bin/env python3
"""Exploratory R&D (P11): Elias Omega vs Elias Gamma, Elias Delta, and LEB128 Varint."""
import json
import math
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(6101, 6113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def encode_gamma(n: int) -> str:
    assert n >= 1
    b = bin(n)[2:]
    return "0" * (len(b) - 1) + b


def decode_gamma(bits: str, pos: int = 0) -> tuple[int, int]:
    z = 0
    while pos + z < len(bits) and bits[pos + z] == "0":
        z += 1
    if pos + 2 * z + 1 > len(bits):
        raise ValueError("Truncated Elias Gamma bitstring")
    val = int(bits[pos + z: pos + 2 * z + 1], 2)
    return val, pos + 2 * z + 1


def encode_delta(n: int) -> str:
    assert n >= 1
    b = bin(n)[2:]
    return encode_gamma(len(b)) + b[1:]


def decode_delta(bits: str, pos: int = 0) -> tuple[int, int]:
    length, pos = decode_gamma(bits, pos)
    if pos + length - 1 > len(bits):
        raise ValueError("Truncated Elias Delta bitstring")
    rem = bits[pos: pos + length - 1]
    val = int("1" + rem, 2)
    return val, pos + length - 1


def encode_omega(n: int) -> str:
    assert n >= 1
    parts = ["0"]
    k = n
    while k > 1:
        b = bin(k)[2:]
        parts.append(b)
        k = len(b) - 1
    parts.reverse()
    return "".join(parts)


def decode_omega(bits: str, pos: int = 0) -> tuple[int, int]:
    n = 1
    if pos >= len(bits):
        raise ValueError("Truncated Elias Omega bitstring")
    while bits[pos] != "0":
        if pos + n + 1 > len(bits):
            raise ValueError("Truncated Elias Omega bitstring")
        next_n = int(bits[pos: pos + n + 1], 2)
        pos += n + 1
        n = next_n
        if pos >= len(bits):
            raise ValueError("Truncated Elias Omega bitstring")
    return n, pos + 1


def encode_leb128_bits(n: int) -> int:
    assert n >= 1
    bytes_used = 1
    v = n
    while v >= 0x80:
        v >>= 7
        bytes_used += 1
    return bytes_used * 8


def sample_regime(regime: str, rng: random.Random, count: int = 4000) -> list[int]:
    if regime == "small_geom":
        out = []
        for _ in range(count):
            k = 1
            while rng.random() > 0.55 and k < 64:
                k += 1
            out.append(k)
        return out
    elif regime == "medium_zipf":
        # Approximate Zipf s=1.15 on 1..4096
        weights = [1.0 / (i ** 1.15) for i in range(1, 4097)]
        cdf = []
        acc = 0.0
        for w in weights:
            acc += w
            cdf.append(acc)
        total = cdf[-1]
        out = []
        import bisect
        for _ in range(count):
            u = rng.random() * total
            out.append(bisect.bisect_left(cdf, u) + 1)
        return out
    elif regime == "heavy_loguniform":
        # Log-uniform integers spanning 1..10^7
        return [max(1, int(10 ** (rng.random() * 7.0))) for _ in range(count)]
    raise ValueError(regime)


def paired_t_df11(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": None,
            "deterministic": True,
            "significant_p05": abs(mean_d) > 1e-12,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "deterministic": False,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
    }


def verify_roundtrip() -> None:
    test_vals = list(range(1, 300)) + [1023, 1024, 65535, 10**6, 9876543]
    for v in test_vals:
        g = encode_gamma(v)
        gv, gp = decode_gamma(g, 0)
        assert gv == v and gp == len(g)
        d = encode_delta(v)
        dv, dp = decode_delta(d, 0)
        assert dv == v and dp == len(d)
        o = encode_omega(v)
        ov, op = decode_omega(o, 0)
        assert ov == v and op == len(o)


def main() -> None:
    verify_roundtrip()
    regimes = ["small_geom", "medium_zipf", "heavy_loguniform"]
    methods = ["omega", "gamma", "delta", "leb128"]
    per_regime: dict[str, dict] = {}

    for reg in regimes:
        raw = {m: [] for m in methods}
        for seed in SEEDS:
            rng = random.Random(seed)
            nums = sample_regime(reg, rng, count=4000)
            n = len(nums)
            raw["omega"].append(sum(len(encode_omega(x)) for x in nums) / n)
            raw["gamma"].append(sum(len(encode_gamma(x)) for x in nums) / n)
            raw["delta"].append(sum(len(encode_delta(x)) for x in nums) / n)
            raw["leb128"].append(sum(encode_leb128_bits(x) for x in nums) / n)

        summary = {
            m: {"mean_bpi": float(np.mean(raw[m])), "sd_bpi": float(np.std(raw[m], ddof=1))}
            for m in methods
        }
        tests = {
            f"omega_minus_{base}": paired_t_df11(raw["omega"], raw[base])
            for base in ["gamma", "delta", "leb128"]
        }
        omega_wins_all = all(
            tests[f"omega_minus_{b}"]["mean_diff"] < 0 and tests[f"omega_minus_{b}"]["significant_p05"]
            for b in ["gamma", "delta", "leb128"]
        )
        per_regime[reg] = {
            "summary": summary,
            "paired_tests": tests,
            "omega_wins_all_baselines": omega_wins_all,
        }

    wins = sum(1 for r in regimes if per_regime[r]["omega_wins_all_baselines"])
    if wins == len(regimes):
        verdict = "成立"
    elif wins >= 1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).resolve().parent
    results = {
        "project": "elias-omega-vs-gamma-delta-varint-lab--gem61g4--p11",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT_DF11,
        "hypothesis": "Elias Omega coding achieves strictly lower bits-per-integer than Elias Gamma, Elias Delta, and LEB128 Varint across small geometric, medium Zipf, and heavy-tail log-uniform integer distributions.",
        "verdict": verdict,
        "regimes_won_by_omega": wins,
        "per_regime": per_regime,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Plot clean grouped bar chart
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
    x = np.arange(len(regimes))
    width = 0.19
    labels_pretty = ["Small Geometric\n(p=0.55)", "Medium Zipf\n(s=1.15, N=4096)", "Heavy Log-Uniform\n(1..10^7)"]
    colors = ["#2563eb", "#16a34a", "#f59e0b", "#dc2626"]
    names = ["Elias Omega", "Elias Gamma", "Elias Delta", "LEB128 Varint"]

    for idx, (m, name, col) in enumerate(zip(methods, names, colors)):
        means = [per_regime[r]["summary"][m]["mean_bpi"] for r in regimes]
        sds = [per_regime[r]["summary"][m]["sd_bpi"] for r in regimes]
        bars = ax.bar(x + (idx - 1.5) * width, means, width, yerr=sds, capsize=3, label=name, color=col, alpha=0.9)
        for bar, val in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.45, f"{val:.2f}", ha="center", va="bottom", fontsize=7.5)

    ax.set_ylabel("Mean Bits per Integer (lower is better)")
    ax.set_title(f"Universal Integer Codecs Comparison (12 Seeds, 4000 ints/seed) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels_pretty)
    ax.set_ylim(0, max(per_regime[r]["summary"][m]["mean_bpi"] for r in regimes for m in methods) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P11 DONE: verdict={verdict}, wins={wins}/3")
    for r in regimes:
        s = per_regime[r]["summary"]
        print(f"  {r}: omega={s['omega']['mean_bpi']:.3f}, gamma={s['gamma']['mean_bpi']:.3f}, delta={s['delta']['mean_bpi']:.3f}, leb128={s['leb128']['mean_bpi']:.3f}, omega_wins={per_regime[r]['omega_wins_all_baselines']}")


if __name__ == "__main__":
    main()
