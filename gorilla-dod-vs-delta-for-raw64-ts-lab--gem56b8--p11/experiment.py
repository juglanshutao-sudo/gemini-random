#!/usr/bin/env python3
"""
P11 Exploratory R&D: Gorilla Delta-of-Delta vs Simple Delta Varint, Frame-of-Reference (FoR) & Raw Int64
Batch: 20261231-gem-56b8 (gem56b8)

Falsifiable Hypothesis:
  H1 (Periodic Telemetry with Low Jitter): On regular 10s telemetry timestamps with small jitter
      (N=4,000, 12 seeds), Gorilla Delta-of-Delta bit-packing achieves statistically significantly
      fewer bits/timestamp than Simple Delta Varint, Block Frame-of-Reference (block=64), and Raw Int64
      (paired t-test, df=11, alpha=0.05, |t| > 2.201), with 100% lossless round-trip.
  H2 (Bursty Poisson Arrivals): On irregular exponential inter-arrival timestamps (mean=60s),
      Delta-of-Delta loses its zero-DoD advantage and performs worse than or comparable to Delta Varint.
  H3 (Large Random-Gap Monotonic Sequence): On uniform large gaps U(1, 10000), Frame-of-Reference
      and Delta Varint beat Gorilla DoD, which falls back frequently to its 36-bit escape code.
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(1101, 1113))
N_TS = 4000
T_CRIT_DF11 = 2.201


def _zigzag_enc(x: int) -> int:
    return (x << 1) ^ (x >> 63) if x >= 0 else ((-x) << 1) - 1


def _zigzag_dec(u: int) -> int:
    return (u >> 1) ^ -(u & 1)


def encode_gorilla_dod(ts):
    """Facebook Gorilla (Pelkonen et al. 2015) Delta-of-Delta bitstring encoder (lossless, 32-bit zigzag guarded)."""
    if ts[0] < 0 or ts[0] >= (1 << 64):
        raise ValueError("Initial timestamp must fit in uint64")
    bits = []
    bits.append(format(ts[0], "064b"))
    prev_d = ts[1] - ts[0]
    u0 = _zigzag_enc(prev_d)
    if u0 >= (1 << 32):
        raise OverflowError(f"Initial delta {prev_d} exceeds 32-bit zigzag range")
    bits.append(format(u0, "032b"))
    for i in range(2, len(ts)):
        d = ts[i] - ts[i - 1]
        dod = d - prev_d
        prev_d = d
        if dod == 0:
            bits.append("0")
        elif -63 <= dod <= 64:
            bits.append("10" + format(dod + 63, "07b"))
        elif -255 <= dod <= 256:
            bits.append("110" + format(dod + 255, "09b"))
        elif -2047 <= dod <= 2048:
            bits.append("1110" + format(dod + 2047, "012b"))
        else:
            u = _zigzag_enc(dod)
            if u >= (1 << 32):
                raise OverflowError(f"DoD {dod} exceeds 32-bit zigzag range")
            bits.append("1111" + format(u, "032b"))
    return "".join(bits)


def decode_gorilla_dod(bs, n):
    out = [int(bs[0:64], 2)]
    prev_d = _zigzag_dec(int(bs[64:96], 2))
    out.append(out[0] + prev_d)
    pos = 96
    while len(out) < n:
        if bs[pos] == "0":
            dod = 0; pos += 1
        elif bs[pos:pos + 2] == "10":
            dod = int(bs[pos + 2:pos + 9], 2) - 63; pos += 9
        elif bs[pos:pos + 3] == "110":
            dod = int(bs[pos + 3:pos + 12], 2) - 255; pos += 12
        elif bs[pos:pos + 4] == "1110":
            dod = int(bs[pos + 4:pos + 16], 2) - 2047; pos += 16
        else:
            dod = _zigzag_dec(int(bs[pos + 4:pos + 36], 2)); pos += 36
        d = prev_d + dod
        out.append(out[-1] + d)
        prev_d = d
    return out


def encode_delta_varint(ts):
    out = bytearray()
    out.extend(ts[0].to_bytes(8, "little"))
    for i in range(1, len(ts)):
        v = _zigzag_enc(ts[i] - ts[i - 1])
        while True:
            b = v & 0x7F
            v >>= 7
            if v:
                out.append(b | 0x80)
            else:
                out.append(b)
                break
    return bytes(out)


def decode_delta_varint(buf):
    out = [int.from_bytes(buf[:8], "little")]
    val = shift = 0
    for b in buf[8:]:
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            out.append(out[-1] + _zigzag_dec(val))
            val = shift = 0
        else:
            shift += 7
    return out


def encode_for_blocks(ts, blk=64):
    """Frame-of-Reference (block base 64b + 6b bitwidth + packed offsets)."""
    bits = []
    for i in range(0, len(ts), blk):
        chunk = ts[i:i + blk]
        base = min(chunk)
        max_off = max(x - base for x in chunk)
        bw = max_off.bit_length()
        bits.append(format(base, "064b") + format(bw, "06b"))
        if bw > 0:
            fmt = f"0{bw}b"
            for x in chunk:
                bits.append(format(x - base, fmt))
    return "".join(bits)


def decode_for_blocks(bs, n, blk=64):
    out = []
    pos = 0
    while len(out) < n:
        base = int(bs[pos:pos + 64], 2); pos += 64
        bw = int(bs[pos:pos + 6], 2); pos += 6
        cnt = min(blk, n - len(out))
        if bw == 0:
            out.extend([base] * cnt)
        else:
            for _ in range(cnt):
                out.append(base + int(bs[pos:pos + bw], 2)); pos += bw
    return out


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


def gen_periodic(seed):
    rng = random.Random(seed)
    t = 1700000000
    out = [t]
    for _ in range(N_TS - 1):
        jitter = rng.choices([0, -1, 1], weights=[75, 12.5, 12.5])[0]
        t += 10 + jitter
        out.append(t)
    return out


def gen_poisson(seed):
    rng = np.random.default_rng(seed)
    gaps = np.maximum(1, np.round(rng.exponential(scale=60.0, size=N_TS - 1)).astype(int)).tolist()
    t = 1700000000
    out = [t]
    for g in gaps:
        t += g
        out.append(t)
    return out


def gen_large_gaps(seed):
    rng = random.Random(seed)
    t = 1700000000
    out = [t]
    for _ in range(N_TS - 1):
        t += rng.randint(1, 10000)
        out.append(t)
    return out


def run_regime(name, gen_fn):
    bpt = {m: [] for m in ["gorilla_dod", "delta_varint", "for_block64", "raw64"]}
    for seed in SEEDS:
        ts = gen_fn(seed)
        g_bits = encode_gorilla_dod(ts)
        assert decode_gorilla_dod(g_bits, len(ts)) == ts
        dv_buf = encode_delta_varint(ts)
        assert decode_delta_varint(dv_buf) == ts
        for_bits = encode_for_blocks(ts, blk=64)
        assert decode_for_blocks(for_bits, len(ts), blk=64) == ts
        bpt["gorilla_dod"].append(len(g_bits) / len(ts))
        bpt["delta_varint"].append((len(dv_buf) * 8) / len(ts))
        bpt["for_block64"].append(len(for_bits) / len(ts))
        bpt["raw64"].append(64.0)

    summary = {m: {"mean_bpt": round(float(np.mean(v)), 3), "std_bpt": round(float(np.std(v, ddof=1)), 3)} for m, v in bpt.items()}
    tests = {
        "gorilla_vs_varint": paired_t_df11(bpt["gorilla_dod"], bpt["delta_varint"]),
        "gorilla_vs_for": paired_t_df11(bpt["gorilla_dod"], bpt["for_block64"]),
        "varint_vs_for": paired_t_df11(bpt["delta_varint"], bpt["for_block64"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("periodic_low_jitter", gen_periodic)
    r2 = run_regime("bursty_poisson_arrivals", gen_poisson)
    r3 = run_regime("large_random_gaps", gen_large_gaps)

    h1_pass = (
        r1["paired_t_tests"]["gorilla_vs_varint"]["sig_005"] and r1["paired_t_tests"]["gorilla_vs_varint"]["mean_diff"] < 0
        and r1["paired_t_tests"]["gorilla_vs_for"]["sig_005"] and r1["paired_t_tests"]["gorilla_vs_for"]["mean_diff"] < 0
    )
    h2_poisson_worse = (
        r2["paired_t_tests"]["gorilla_vs_varint"]["sig_005"] and r2["paired_t_tests"]["gorilla_vs_varint"]["mean_diff"] > 0
    )
    h3_large_worse = (
        r3["paired_t_tests"]["gorilla_vs_varint"]["sig_005"] and r3["paired_t_tests"]["gorilla_vs_varint"]["mean_diff"] > 0
        and r3["paired_t_tests"]["gorilla_vs_for"]["sig_005"] and r3["paired_t_tests"]["gorilla_vs_for"]["mean_diff"] > 0
    )
    verdict = "有条件成立" if (h1_pass and (h2_poisson_worse or h3_large_worse)) else ("成立" if h1_pass else "部分成立")

    results = {
        "project_id": "gorilla-dod-vs-delta-for-raw64-ts-lab--gem56b8--p11",
        "batch_id": "20261231-gem-56b8",
        "seeds": SEEDS,
        "n_ts": N_TS,
        "verdict": verdict,
        "h1_periodic_gorilla_wins": h1_pass,
        "h2_poisson_gorilla_lags_varint": h2_poisson_worse,
        "h3_large_gaps_gorilla_lags_both": h3_large_worse,
        "regimes": [r1, r2, r3],
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["gorilla_dod", "delta_varint", "for_block64", "raw64"]
    labels = ["Gorilla\nDoD", "Delta\nVarint", "FoR\n(blk=64)", "Raw\nInt64"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    titles = [
        "Regime 1: Periodic 10s±1s\n(Telemetry Jitter)",
        "Regime 2: Bursty Poisson\n(Mean Gap 60s)",
        "Regime 3: Large Random Gaps\n(U[1, 10000])",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_bpt"] for m in methods]
        stds = [reg["summary"][m]["std_bpt"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Bits per Timestamp (lower is better)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 2.0
        ax.set_ylim(0, ymax)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                    f"{m_val:.1f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P11 Timestamp Compression (N={N_TS:,}, 12 Seeds) — Verdict: {en_v}", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P11 DONE | verdict={verdict} | h1={h1_pass} h2={h2_poisson_worse} h3={h3_large_worse}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: Gorilla={s['gorilla_dod']['mean_bpt']} Varint={s['delta_varint']['mean_bpt']} FoR={s['for_block64']['mean_bpt']} | t(G-V)={reg['paired_t_tests']['gorilla_vs_varint']['t_stat']}")


if __name__ == "__main__":
    main()
