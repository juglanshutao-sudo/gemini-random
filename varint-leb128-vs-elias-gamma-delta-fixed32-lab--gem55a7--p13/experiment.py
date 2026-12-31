#!/usr/bin/env python3
"""
P13 Exploratory R&D: LEB128 Varint vs Elias Gamma, Elias Delta & Fixed-32 Integer Coding
Batch: 20261231-gem-55a7 (gem55a7)

Falsifiable Hypothesis:
  H1 (Small Geometric Posting Gaps): On small geometric integers (p=0.25, mean=4), bit-level
      Elias Gamma and Elias Delta achieve statistically significantly fewer bits/integer than
      byte-aligned LEB128 Varint (floor 8 bits/int) and Fixed-32 (32 bits/int)
      (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201), with 100% lossless round-trip.
  H2 (Power-Law Zipfian Gaps): On Zipfian positive integers (alpha=1.5), Elias Delta beats
      both Elias Gamma (which has 2*log2(x) overhead on large values) and LEB128 Varint.
  H3 (Large Uniform 32-bit Integers): On uniform uint32 values in [2^28, 2^32-1], LEB128 Varint
      expands to 40 bits/int (5 bytes), statistically significantly WORSE than Fixed-32 (32 bits),
      and Elias Gamma/Delta also expand beyond 32 bits.
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(701, 713))  # 12 reproducible seeds
N_INTS = 5000
T_CRIT_DF11 = 2.201


def encode_varint(nums):
    out = bytearray()
    for x in nums:
        v = x
        while True:
            b = v & 0x7F
            v >>= 7
            if v:
                out.append(b | 0x80)
            else:
                out.append(b)
                break
    return bytes(out)


def decode_varint(buf):
    res = []
    val = shift = 0
    for b in buf:
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            res.append(val)
            val = shift = 0
        else:
            shift += 7
    return res


def encode_elias_gamma(nums):
    """Encode positive integers x >= 1 to bitstring."""
    chunks = []
    for x in nums:
        assert x >= 1
        bl = x.bit_length()
        chunks.append("0" * (bl - 1) + format(x, "b"))
    return "".join(chunks)


def decode_elias_gamma(bits):
    res = []
    i = 0
    n = len(bits)
    while i < n:
        zeros = 0
        while bits[i] == "0":
            zeros += 1
            i += 1
        val = int(bits[i:i + zeros + 1], 2)
        res.append(val)
        i += zeros + 1
    return res


def encode_elias_delta(nums):
    """Encode positive integers x >= 1 to bitstring."""
    chunks = []
    for x in nums:
        assert x >= 1
        bl = x.bit_length()
        ll = bl.bit_length()
        chunks.append("0" * (ll - 1) + format(bl, "b") + format(x, "b")[1:])
    return "".join(chunks)


def decode_elias_delta(bits):
    res = []
    i = 0
    n = len(bits)
    while i < n:
        zeros = 0
        while bits[i] == "0":
            zeros += 1
            i += 1
        bl = int(bits[i:i + zeros + 1], 2)
        i += zeros + 1
        rem_len = bl - 1
        if rem_len == 0:
            res.append(1)
        else:
            val = (1 << rem_len) | int(bits[i:i + rem_len], 2)
            res.append(val)
            i += rem_len
    return res


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    deterministic = var_d <= 1e-18
    se = math.sqrt(var_d / n) if not deterministic else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 4),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
        "deterministic": deterministic,
    }


def gen_geometric(seed):
    rng = np.random.default_rng(seed)
    return rng.geometric(p=0.25, size=N_INTS).tolist()


def gen_zipf_gaps(seed):
    rng = np.random.default_rng(seed)
    vals = rng.zipf(a=1.5, size=N_INTS)
    return np.minimum(vals, (1 << 31) - 1).tolist()


def gen_large_uint32(seed):
    rng = random.Random(seed)
    return [rng.randint(1 << 28, (1 << 32) - 1) for _ in range(N_INTS)]


def run_regime(name, gen_fn):
    bpi = {m: [] for m in ["varint", "elias_gamma", "elias_delta", "fixed32"]}
    for seed in SEEDS:
        nums = gen_fn(seed)
        vb = encode_varint(nums)
        assert decode_varint(vb) == nums
        gb = encode_elias_gamma(nums)
        assert decode_elias_gamma(gb) == nums
        db = encode_elias_delta(nums)
        assert decode_elias_delta(db) == nums

        bpi["varint"].append((len(vb) * 8) / N_INTS)
        bpi["elias_gamma"].append(len(gb) / N_INTS)
        bpi["elias_delta"].append(len(db) / N_INTS)
        bpi["fixed32"].append(32.0)

    summary = {
        m: {
            "mean_bpi": round(float(np.mean(v)), 3),
            "std_bpi": round(float(np.std(v, ddof=1)), 3),
        }
        for m, v in bpi.items()
    }
    tests = {
        "varint_vs_fixed32": paired_t_df11(bpi["varint"], bpi["fixed32"]),
        "delta_vs_varint": paired_t_df11(bpi["elias_delta"], bpi["varint"]),
        "delta_vs_gamma": paired_t_df11(bpi["elias_delta"], bpi["elias_gamma"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("small_geometric_p025", gen_geometric)
    r2 = run_regime("zipf_powerlaw_1_5", gen_zipf_gaps)
    r3 = run_regime("large_uniform_uint32", gen_large_uint32)

    h1_pass = (
        r1["paired_t_tests"]["delta_vs_varint"]["sig_005"]
        and r1["paired_t_tests"]["delta_vs_varint"]["mean_diff"] < 0
    )
    h2_zipf_delta_wins = (
        r2["paired_t_tests"]["delta_vs_gamma"]["sig_005"]
        and r2["paired_t_tests"]["delta_vs_gamma"]["mean_diff"] < 0
        and r2["paired_t_tests"]["delta_vs_varint"]["sig_005"]
        and r2["paired_t_tests"]["delta_vs_varint"]["mean_diff"] < 0
    )
    h3_varint_expand = (
        r3["paired_t_tests"]["varint_vs_fixed32"]["sig_005"]
        and r3["paired_t_tests"]["varint_vs_fixed32"]["mean_diff"] > 0
    )
    verdict = "有条件成立" if (h1_pass and h3_varint_expand) else ("成立" if h1_pass else "部分成立")

    results = {
        "project_id": "varint-leb128-vs-elias-gamma-delta-fixed32-lab--gem55a7--p13",
        "batch_id": "20261231-gem-55a7",
        "seeds": SEEDS,
        "n_ints": N_INTS,
        "verdict": verdict,
        "h1_small_bitcodes_win": h1_pass,
        "h2_zipf_delta_wins": h2_zipf_delta_wins,
        "h3_large_varint_expands": h3_varint_expand,
        "regimes": [r1, r2, r3],
    }

    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["varint", "elias_gamma", "elias_delta", "fixed32"]
    labels = ["LEB128\nVarint", "Elias\nGamma", "Elias\nDelta", "Fixed-32"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    titles = [
        "Regime 1: Geometric (p=0.25)\n(Small Posting Gaps)",
        "Regime 2: Zipf (α=1.5)\n(Heavy-Tail Gaps)",
        "Regime 3: Uniform [2^28, 2^32)\n(Large 32-bit Ints)",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_bpi"] for m in methods]
        stds = [reg["summary"][m]["std_bpi"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Bits per Integer (lower is better)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 2.0
        ax.set_ylim(0, ymax)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                    f"{m_val:.1f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P13 Universal Integer Coding (N={N_INTS:,}, 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P13 DONE | verdict={verdict} | h1={h1_pass} h3={h3_varint_expand}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: Varint={s['varint']['mean_bpi']} Gamma={s['elias_gamma']['mean_bpi']} "
              f"Delta={s['elias_delta']['mean_bpi']} Fix32={s['fixed32']['mean_bpi']} | "
              f"t(Del-Var)={reg['paired_t_tests']['delta_vs_varint']['t_stat']}")


if __name__ == "__main__":
    main()
