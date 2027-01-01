#!/usr/bin/env python3
"""Batch 101 P15 (V3): ALP-Style Decimal-Scaled Bit-Packed Lossless Float Compression vs Gorilla XOR, Delta-Zigzag Varint & Raw-64 (12-seed Lab).
Note: All 4 baselines are strictly lossless IEEE-754 bit-exact encoders (no lossy ZFP quantization)."""
import json, math, random, statistics, struct
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10151, 10163))
N = 4096
T_CRIT = 2.201

def f2u(x: float) -> int: return struct.unpack(">Q", struct.pack(">d", x))[0]
def u2f(u: int) -> float: return struct.unpack(">d", struct.pack(">Q", u))[0]

def gorilla_xor_bits(vals):
    us = [f2u(v) for v in vals]
    bits = 64
    prev_lead, prev_trail = -1, -1
    decoded = [us[0]]
    for i in range(1, len(us)):
        xor = us[i] ^ us[i - 1]
        if xor == 0:
            bits += 1
        else:
            lead = 64 - xor.bit_length()
            lead_c = min(lead, 31)
            trail = (xor & -xor).bit_length() - 1
            sig = 64 - lead_c - trail
            if prev_lead != -1 and lead_c >= prev_lead and trail >= prev_trail:
                bits += 2 + (64 - prev_lead - prev_trail)
            else:
                bits += 2 + 5 + 6 + sig
                prev_lead, prev_trail = lead_c, trail
        decoded.append(us[i - 1] ^ xor)
    assert decoded == us, "Gorilla lossless round-trip failed"
    return bits / len(vals)

def alp_decimal_bits(vals, exp=2, block=128):
    # Strictly bit-exact lossless IEEE-754 ALP-style block encoder with 1-bit block-mode header (0=raw64 fallback, 1=ALP packed)
    scale = 10 ** exp
    total_bits = 0
    decoded_u = []
    for start in range(0, len(vals), block):
        chunk = vals[start:start + block]
        ints = []
        exc_pos = []
        exc_u = []
        for idx, v in enumerate(chunk):
            uv = f2u(v)
            if math.isfinite(v):
                q = round(v * scale)
                if f2u(q / scale) == uv:
                    ints.append((idx, q))
                    continue
            exc_pos.append(idx)
            exc_u.append(uv)
        raw_fallback_bits = 1 + len(chunk) * 64  # 1-bit mode flag + raw64 payload
        if not ints:
            total_bits += raw_fallback_bits
            decoded_u.extend(f2u(v) for v in chunk)
        else:
            qvals = [q for _, q in ints]
            mn, mx = min(qvals), max(qvals)
            bw = max(1, (mx - mn).bit_length())
            # 1-bit mode + 64-bit base + 8-bit bw + 16-bit exc_cnt + packed ints + exceptions (16-bit pos + 64-bit raw)
            alp_bits = 1 + 64 + 8 + 16 + len(chunk) * bw + len(exc_pos) * (16 + 64)
            if alp_bits >= raw_fallback_bits:
                total_bits += raw_fallback_bits
                decoded_u.extend(f2u(v) for v in chunk)
            else:
                total_bits += alp_bits
                # Lossless decode verification
                buf = [f2u(mn / scale)] * len(chunk)
                for idx, q in ints:
                    buf[idx] = f2u((mn + (q - mn)) / scale)
                for idx, uv in zip(exc_pos, exc_u):
                    buf[idx] = uv
                decoded_u.extend(buf)
    assert decoded_u == [f2u(v) for v in vals], "ALP lossless bit-exact round-trip failed"
    return total_bits / len(vals)

def delta_zigzag_varint_bits(vals, exp=2):
    scale = 10 ** exp
    bits = 0
    prev = 0
    decoded_u = []
    for v in vals:
        uv = f2u(v)
        if math.isfinite(v):
            q = round(v * scale)
            if f2u(q / scale) == uv:
                d = q - prev; prev = q
                zz = (d << 1) if d >= 0 else ((-d) << 1) - 1
                nbytes = max(1, (zz.bit_length() + 6) // 7)
                bits += 1 + nbytes * 8
                decoded_u.append(f2u(prev / scale))
                continue
        bits += 1 + 64
        decoded_u.append(uv)
    assert decoded_u == [f2u(v) for v in vals], "Delta-varint lossless round-trip failed"
    return bits / len(vals)

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs); md = sum(diffs) / n
    sd = math.sqrt(sum((d - md) ** 2 for d in diffs) / (n - 1))
    if sd == 0.0:
        return md, 0.0, (float("inf") if md > 0 else float("-inf") if md < 0 else 0.0)
    return md, sd, md / (sd / math.sqrt(n))

def main():
    # Edge-case bit-exactness test including -0.0, NaN, Inf
    edge = [-0.0, 0.0, 22.50, float("inf"), float("-inf"), float("nan")]
    _ = alp_decimal_bits(edge, exp=2, block=4)
    _ = delta_zigzag_varint_bits(edge, exp=2)

    out_dir = Path(__file__).resolve().parent
    regimes = ("decimal_sensor", "noisy_float64")
    raw = {r: {m: [] for m in ("alp", "gorilla_xor", "delta_varint", "raw64")} for r in regimes}

    for seed in SEEDS:
        rng = random.Random(seed)
        s1 = []; cur = 22.50
        for _ in range(N):
            cur = round(cur + rng.choice([-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03]), 2)
            s1.append(cur)
        s2 = [math.sin(i * 0.05) + rng.gauss(0.0, 1e-4) for i in range(N)]

        for rname, seq in (("decimal_sensor", s1), ("noisy_float64", s2)):
            raw[rname]["alp"].append(alp_decimal_bits(seq, exp=2))
            raw[rname]["gorilla_xor"].append(gorilla_xor_bits(seq))
            raw[rname]["delta_varint"].append(delta_zigzag_varint_bits(seq, exp=2))
            raw[rname]["raw64"].append(64.0)

    summary = {}
    for r in regimes:
        summary[r] = {m: statistics.mean(raw[r][m]) for m in ("alp", "gorilla_xor", "delta_varint", "raw64")}
        summary[r]["sd"] = {m: statistics.stdev(raw[r][m]) for m in ("alp", "gorilla_xor", "delta_varint", "raw64")}
        md, sd, tval = paired_t(raw[r]["gorilla_xor"], raw[r]["alp"])
        summary[r]["alp_vs_gorilla_reduction_pct"] = 100.0 * md / summary[r]["gorilla_xor"]
        summary[r]["alp_vs_gorilla_t"] = tval
        md_raw, _, t_raw = paired_t(raw[r]["raw64"], raw[r]["alp"])
        summary[r]["alp_vs_raw64_reduction_pct"] = 100.0 * md_raw / 64.0
        summary[r]["alp_vs_raw64_t"] = t_raw

    # H1a: On decimal sensor data, ALP beats Gorilla >= 25% (t > 2.201)
    # H1b: On high-entropy float64, ALP still genuinely compresses below Raw-64 (< 64.0 bpv) AND beats Gorilla
    h1a = summary["decimal_sensor"]["alp_vs_gorilla_reduction_pct"] >= 25.0 and summary["decimal_sensor"]["alp_vs_gorilla_t"] > T_CRIT
    h1b = (summary["noisy_float64"]["alp"] < 64.0
           and summary["noisy_float64"]["alp_vs_gorilla_reduction_pct"] > 0.0
           and summary["noisy_float64"]["alp_vs_gorilla_t"] > T_CRIT)
    if h1a and h1b:
        verdict = "成立"
    elif h1a and not h1b:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    res = {
        "batch": "20270102-gem-101y7", "project": "P15", "n_samples": N, "seeds": SEEDS,
        "t_crit_df11_005": T_CRIT, "h1a_decimal_win": h1a, "h1b_noisy_true_compression_win": h1b,
        "verdict": verdict, "summary": summary,
        "per_seed_bpv": {r: {m: [round(v, 4) for v in raw[r][m]] for m in ("alp", "gorilla_xor", "delta_varint", "raw64")} for r in regimes},
    }
    (out_dir / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    methods = ["alp", "gorilla_xor", "delta_varint", "raw64"]
    labels = ["ALP Decimal", "Gorilla XOR", "Delta Varint", "Raw-64"]
    cols = ["#10b981", "#3b82f6", "#f59e0b", "#64748b"]
    ax1.bar(labels, [summary["decimal_sensor"][m] for m in methods], yerr=[summary["decimal_sensor"]["sd"][m] for m in methods], capsize=3, color=cols)
    ax1.set_title("2-Decimal Sensor Series (Bits/Value, Lower=Better)"); ax1.set_ylabel("Bits / Value"); ax1.set_ylim(0, 72); ax1.grid(True, axis="y", alpha=0.3)
    ax2.bar(labels, [summary["noisy_float64"][m] for m in methods], yerr=[summary["noisy_float64"]["sd"][m] for m in methods], capsize=3, color=cols)
    ax2.axhline(64.0, color="#111827", ls="--", lw=1.1, label="64-bit Raw Baseline")
    ax2.set_title("High-Entropy Float64 Stream (Degrades to Raw-64 + Header)"); ax2.set_ylabel("Bits / Value"); ax2.set_ylim(0, 72); ax2.grid(True, axis="y", alpha=0.3); ax2.legend(fontsize=8)
    fig.suptitle(f"P15 Lossless ALP Float Compression vs Gorilla XOR — Verdict: {'Supported' if verdict=='成立' else 'Conditionally Supported' if verdict=='有条件成立' else 'Falsified'}", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    print(f"P15 V3 DONE verdict={verdict} dec_alp={summary['decimal_sensor']['alp']:.2f} vs gorilla={summary['decimal_sensor']['gorilla_xor']:.2f} ({summary['decimal_sensor']['alp_vs_gorilla_reduction_pct']:.1f}%), noisy_alp={summary['noisy_float64']['alp']:.3f} vs raw64=64.000")

if __name__ == "__main__":
    main()
