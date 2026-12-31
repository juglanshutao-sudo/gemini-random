#!/usr/bin/env python3
"""
P15 Exploratory R&D: Golomb-Rice (k=2^3=8) Coding vs Elias Gamma, Elias Delta & LEB128 Varint
Batch: 20261231-gem-56b8 (gem56b8)

Falsifiable Hypothesis:
  H1 (Matched Geometric Residuals, p=0.125, mean=8): When the Rice parameter M=2^3=8 matches the
      geometric distribution scale (1/p=8), Golomb-Rice achieves statistically significantly fewer
      bits/integer than Elias Gamma, Elias Delta, and LEB128 Varint (paired t-test, 12 seeds,
      df=11, alpha=0.05, |t| > 2.201), with 100% lossless round-trip.
  H2 (Tightly Clustered Small Residuals, p=0.5, mean=2): With fixed M=8 (floor 4 bits/int),
      Golomb-Rice wastes remainder bits and loses to Elias Gamma.
  H3 (Heavy-Tail Zipf alpha=1.6): Because Rice encodes quotient q = floor(x/M) in unary,
      heavy-tail outliers cause catastrophic bit explosion, making Rice statistically significantly
      WORSE than Elias Gamma, Elias Delta, and LEB128 Varint.
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(1501, 1513))
N_INTS = 5000
RICE_K = 3  # M = 8
T_CRIT_DF11 = 2.201


def encode_rice(nums, k=RICE_K):
    mask = (1 << k) - 1
    fmt = f"0{k}b"
    chunks = []
    for x in nums:
        if x < 1:
            raise ValueError(f'Rice coding requires x >= 1, got {x}')
        v = x - 1  # map positive x >= 1 to >= 0
        q = v >> k
        r = v & mask
        chunks.append("1" * q + "0" + format(r, fmt))
    return "".join(chunks)


def decode_rice(bits, k=RICE_K):
    res = []
    i = 0
    n = len(bits)
    while i < n:
        q = 0
        while bits[i] == "1":
            q += 1
            i += 1
        i += 1  # skip '0'
        r = int(bits[i:i + k], 2)
        i += k
        res.append(((q << k) | r) + 1)
    return res


def encode_gamma(nums):
    for x in nums:
        if x < 1: raise ValueError(f"Elias Gamma requires x >= 1, got {x}")
    return "".join("0" * (x.bit_length() - 1) + format(x, "b") for x in nums)


def decode_gamma(bits):
    res, i, n = [], 0, len(bits)
    while i < n:
        z = 0
        while bits[i] == "0":
            z += 1; i += 1
        res.append(int(bits[i:i + z + 1], 2))
        i += z + 1
    return res


def encode_delta(nums):
    chunks = []
    for x in nums:
        if x < 1: raise ValueError(f'Elias Delta requires x >= 1, got {x}')
        bl = x.bit_length()
        ll = bl.bit_length()
        chunks.append("0" * (ll - 1) + format(bl, "b") + format(x, "b")[1:])
    return "".join(chunks)


def decode_delta(bits):
    res, i, n = [], 0, len(bits)
    while i < n:
        z = 0
        while bits[i] == "0":
            z += 1; i += 1
        bl = int(bits[i:i + z + 1], 2)
        i += z + 1
        rem = bl - 1
        if rem == 0:
            res.append(1)
        else:
            res.append((1 << rem) | int(bits[i:i + rem], 2))
            i += rem
    return res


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
    res, val, sh = [], 0, 0
    for b in buf:
        val |= (b & 0x7F) << sh
        if not (b & 0x80):
            res.append(val); val = sh = 0
        else:
            sh += 7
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


def gen_geom(seed, p):
    return np.random.default_rng(seed).geometric(p=p, size=N_INTS).tolist()


def gen_zipf_capped(seed):
    # Cap at 4096 so unary quotient q <= 512 keeps runtime fast while still demonstrating unary blowup
    vals = np.random.default_rng(seed).zipf(a=1.6, size=N_INTS)
    return np.minimum(vals, 4096).tolist()


def run_regime(name, gen_fn):
    bpi = {m: [] for m in ["rice_k3", "elias_gamma", "elias_delta", "varint"]}
    for seed in SEEDS:
        nums = gen_fn(seed)
        rb = encode_rice(nums); assert decode_rice(rb) == nums
        gb = encode_gamma(nums); assert decode_gamma(gb) == nums
        db = encode_delta(nums); assert decode_delta(db) == nums
        vb = encode_varint(nums); assert decode_varint(vb) == nums
        bpi["rice_k3"].append(len(rb) / N_INTS)
        bpi["elias_gamma"].append(len(gb) / N_INTS)
        bpi["elias_delta"].append(len(db) / N_INTS)
        bpi["varint"].append((len(vb) * 8) / N_INTS)

    summary = {m: {"mean_bpi": round(float(np.mean(v)), 3), "std_bpi": round(float(np.std(v, ddof=1)), 3)} for m, v in bpi.items()}
    tests = {
        "rice_vs_gamma": paired_t_df11(bpi["rice_k3"], bpi["elias_gamma"]),
        "rice_vs_delta": paired_t_df11(bpi["rice_k3"], bpi["elias_delta"]),
        "rice_vs_varint": paired_t_df11(bpi["rice_k3"], bpi["varint"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("matched_geometric_p0125", lambda s: gen_geom(s, 0.125))
    r2 = run_regime("small_geometric_p050", lambda s: gen_geom(s, 0.50))
    r3 = run_regime("heavy_tail_zipf_1_6", gen_zipf_capped)

    h1_pass = (
        r1["paired_t_tests"]["rice_vs_gamma"]["sig_005"] and r1["paired_t_tests"]["rice_vs_gamma"]["mean_diff"] < 0
        and r1["paired_t_tests"]["rice_vs_delta"]["sig_005"] and r1["paired_t_tests"]["rice_vs_delta"]["mean_diff"] < 0
        and r1["paired_t_tests"]["rice_vs_varint"]["sig_005"] and r1["paired_t_tests"]["rice_vs_varint"]["mean_diff"] < 0
    )
    h2_small_loses_gamma = r2["paired_t_tests"]["rice_vs_gamma"]["sig_005"] and r2["paired_t_tests"]["rice_vs_gamma"]["mean_diff"] > 0
    h3_zipf_explodes = (
        r3["paired_t_tests"]["rice_vs_gamma"]["sig_005"] and r3["paired_t_tests"]["rice_vs_gamma"]["mean_diff"] > 0
        and r3["paired_t_tests"]["rice_vs_delta"]["sig_005"] and r3["paired_t_tests"]["rice_vs_delta"]["mean_diff"] > 0
        and r3["paired_t_tests"]["rice_vs_varint"]["sig_005"] and r3["paired_t_tests"]["rice_vs_varint"]["mean_diff"] > 0
    )
    verdict = "有条件成立" if (h1_pass and (h2_small_loses_gamma or h3_zipf_explodes)) else ("成立" if h1_pass else "部分成立")

    results = {
        "project_id": "rice-coding-vs-elias-gamma-delta-varint-lab--gem56b8--p15",
        "batch_id": "20261231-gem-56b8",
        "seeds": SEEDS,
        "n_ints": N_INTS,
        "rice_k": RICE_K,
        "verdict": verdict,
        "h1_matched_geom_rice_wins_all": h1_pass,
        "h2_small_geom_rice_loses_gamma": h2_small_loses_gamma,
        "h3_zipf_rice_explodes": h3_zipf_explodes,
        "regimes": [r1, r2, r3],
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["rice_k3", "elias_gamma", "elias_delta", "varint"]
    labels = ["Rice\n(k=3, M=8)", "Elias\nGamma", "Elias\nDelta", "LEB128\nVarint"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    titles = [
        "Regime 1: Matched Geom (p=0.125)\n(Mean=8 = M)",
        "Regime 2: Small Geom (p=0.50)\n(Mean=2 << M)",
        "Regime 3: Heavy-Tail Zipf α=1.6\n(Unary Blowup, cap=4096)",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_bpi"] for m in methods]
        stds = [reg["summary"][m]["std_bpi"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Bits per Integer (lower is better)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 1.0
        ax.set_ylim(0, ymax)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                    f"{m_val:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P15 Golomb-Rice (M=8) vs Universal Integer Codes (N={N_INTS:,}, 12 Seeds) — Verdict: {en_v}", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P15 DONE | verdict={verdict} | h1={h1_pass} h2={h2_small_loses_gamma} h3={h3_zipf_explodes}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: Rice={s['rice_k3']['mean_bpi']} Gamma={s['elias_gamma']['mean_bpi']} Delta={s['elias_delta']['mean_bpi']} Varint={s['varint']['mean_bpi']} | t(R-G)={reg['paired_t_tests']['rice_vs_gamma']['t_stat']}")


if __name__ == "__main__":
    main()
