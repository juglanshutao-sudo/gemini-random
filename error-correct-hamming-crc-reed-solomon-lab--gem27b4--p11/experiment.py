#!/usr/bin/env python3
"""Exploratory R&D Lab P11 (Batch 27): Error-Correcting Codes under Random vs Burst Bit Errors.

Compares 4 coding schemes across 12 random seeds (each 400 messages of 36 data bits = 9 nibbles):
  - Uncoded (rate 1.00)
  - Repetition(3) majority vote (rate 0.333)
  - Hamming(7,4) single-bit error correction per 4-bit nibble (rate 0.571)
  - Reed-Solomon RS(15,9) over GF(16) correcting up to t=3 4-bit symbol errors (rate 0.600)

Preregistered Hypotheses:
  H1 (Random BSC p=0.02): RS(15,9) achieves >= 80% lower frame error rate (FER) than Uncoded AND higher code rate than Rep(3).
  H2 (Burst 8-bit contiguous error): RS(15,9) achieves FER <= 0.05 (correcting <= 3 adjacent 4-bit symbols), beating Hamming(7,4) by >= 10x.
  H3 (High-rate BSC p=0.08): RS(15,9) still maintains FER < Rep(3) under heavy independent bit noise (p=0.08).
"""
import argparse, json, math, random, statistics, sys
from pathlib import Path

SEEDS = list(range(2701, 2713))
N_MSGS = 400

# --- GF(16) arithmetic with primitive polynomial x^4 + x + 1 (0x13) ---
GF_EXP = [0] * 32
GF_LOG = [0] * 16
x = 1
for i in range(15):
    GF_EXP[i] = x
    GF_LOG[x] = i
    x <<= 1
    if x & 0x10:
        x ^= 0x13
for i in range(15, 32):
    GF_EXP[i] = GF_EXP[i - 15]


def gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return GF_EXP[GF_LOG[a] + GF_LOG[b]]


def gf_div(a: int, b: int) -> int:
    if a == 0:
        return 0
    return GF_EXP[(GF_LOG[a] - GF_LOG[b]) % 15]


def gf_pow(a: int, n: int) -> int:
    if n == 0:
        return 1
    if a == 0:
        return 0
    return GF_EXP[(GF_LOG[a] * n) % 15]


def poly_mul(p, q):
    res = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            res[i + j] ^= gf_mul(a, b)
    return res


def poly_eval(p, x):
    y = 0
    for c in p:
        y = gf_mul(y, x) ^ c
    return y


# RS(15, 9) generator polynomial: prod_{i=1..6} (x - alpha^i)
RS_GEN = [1]
for i in range(1, 7):
    RS_GEN = poly_mul(RS_GEN, [1, GF_EXP[i]])


def rs_encode(msg9):
    # Systematic encoding: msg9 (9 nibbles) -> 15 nibbles
    rem = list(msg9) + [0] * 6
    for i in range(9):
        coef = rem[i]
        if coef != 0:
            for j in range(1, 7):
                rem[i + j] ^= gf_mul(RS_GEN[j], coef)
    return list(msg9) + rem[9:]


def rs_decode(code15):
    # Syndromes S_1..S_6 (evaluate received polynomial at alpha^1..alpha^6)
    syn = [poly_eval(code15, GF_EXP[i]) for i in range(1, 7)]
    if max(syn) == 0:
        return list(code15[:9])
    # Berlekamp-Massey for error locator polynomial Lambda(x)
    C = [1]
    B = [1]
    L, m, b = 0, 1, 1
    for n in range(6):
        d = syn[n]
        for i in range(1, L + 1):
            d ^= gf_mul(C[i], syn[n - i])
        if d == 0:
            m += 1
        else:
            T = list(C)
            coef = gf_div(d, b)
            if len(C) < len(B) + m:
                C.extend([0] * (len(B) + m - len(C)))
            for i in range(len(B)):
                C[i + m] ^= gf_mul(coef, B[i])
            if 2 * L <= n:
                L = n + 1 - L
                B = T
                b = d
                m = 1
            else:
                m += 1
    if L > 3:
        return list(code15[:9])  # Uncorrectable (> 3 symbol errors)
    # Chien search: find roots of Lambda(alpha^{-p}) = 0 for power p in 0..14 (index 14 - p)
    err_pos = []
    for p in range(15):
        inv_x = GF_EXP[(15 - p) % 15]
        val = 0
        xp = 1
        for c in C:
            val ^= gf_mul(c, xp)
            xp = gf_mul(xp, inv_x)
        if val == 0:
            err_pos.append(p)
    if len(err_pos) != L:
        return list(code15[:9])
    # Forney algorithm: Omega(x) = S(x)*Lambda(x) mod x^6
    # S(x) = syn[0] + syn[1]*x + ... + syn[5]*x^5
    omega = [0] * 6
    for i in range(6):
        for j in range(len(C)):
            if i + j < 6:
                omega[i + j] ^= gf_mul(syn[i], C[j])
    # Formal derivative Lambda'(x) in GF(2^m): odd-index terms shifted down
    lam_deriv = [C[i] if i % 2 == 1 else 0 for i in range(1, len(C))]
    out = list(code15)
    for p in err_pos:
        x_inv = GF_EXP[(15 - p) % 15]
        num = 0
        xp = 1
        for c in omega:
            num ^= gf_mul(c, xp)
            xp = gf_mul(xp, x_inv)
        den = 0
        xp = 1
        for i, c in enumerate(lam_deriv):
            if i % 2 == 0:
                den ^= gf_mul(c, xp)
            xp = gf_mul(xp, x_inv)
        if den == 0:
            return list(code15[:9])
        mag = gf_div(num, den)
        out[14 - p] ^= mag
    return out[:9]


# --- Hamming(7,4) ---
def hamming74_encode_nibble(n: int) -> int:
    d1, d2, d3, d4 = (n >> 3) & 1, (n >> 2) & 1, (n >> 1) & 1, n & 1
    p1 = d1 ^ d2 ^ d4
    p2 = d1 ^ d3 ^ d4
    p3 = d2 ^ d3 ^ d4
    return (p1 << 6) | (p2 << 5) | (d1 << 4) | (p3 << 3) | (d2 << 2) | (d3 << 1) | d4


def hamming74_decode_nibble(c: int) -> int:
    b = [(c >> (6 - i)) & 1 for i in range(7)]
    s1 = b[0] ^ b[2] ^ b[4] ^ b[6]
    s2 = b[1] ^ b[2] ^ b[5] ^ b[6]
    s3 = b[3] ^ b[4] ^ b[5] ^ b[6]
    syn = s1 | (s2 << 1) | (s3 << 2)
    if syn != 0:
        b[syn - 1] ^= 1
    return (b[2] << 3) | (b[4] << 2) | (b[5] << 1) | b[6]


def bits_from_nibbles(nibs, width=4):
    bits = []
    for v in nibs:
        for k in range(width - 1, -1, -1):
            bits.append((v >> k) & 1)
    return bits


def nibbles_from_bits(bits, width=4):
    out = []
    for i in range(0, len(bits), width):
        v = 0
        for b in bits[i:i + width]:
            v = (v << 1) | b
        out.append(v)
    return out


def apply_channel(bits, mode: str, rng: random.Random):
    out = list(bits)
    if mode == "bsc_002":
        for i in range(len(out)):
            if rng.random() < 0.02:
                out[i] ^= 1
    elif mode == "bsc_008":
        for i in range(len(out)):
            if rng.random() < 0.08:
                out[i] ^= 1
    elif mode == "burst_8":
        start = rng.randrange(0, len(out) - 7)
        for i in range(start, start + 8):
            out[i] ^= 1
    return out


def eval_scheme(scheme: str, mode: str, seed: int) -> float:
    rng = random.Random(seed)
    errs = 0
    for _ in range(N_MSGS):
        msg9 = [rng.randrange(16) for _ in range(9)]
        if scheme == "Uncoded":
            tx = bits_from_nibbles(msg9, 4)
            rx = apply_channel(tx, mode, rng)
            dec = nibbles_from_bits(rx, 4)
        elif scheme == "Repetition3":
            raw = bits_from_nibbles(msg9, 4)
            tx = [b for b in raw for _ in range(3)]
            rx = apply_channel(tx, mode, rng)
            dec_bits = [1 if (rx[i] + rx[i + 1] + rx[i + 2]) >= 2 else 0 for i in range(0, len(rx), 3)]
            dec = nibbles_from_bits(dec_bits, 4)
        elif scheme == "Hamming74":
            cws = [hamming74_encode_nibble(n) for n in msg9]
            tx = bits_from_nibbles(cws, 7)
            rx = apply_channel(tx, mode, rng)
            rx_cws = nibbles_from_bits(rx, 7)
            dec = [hamming74_decode_nibble(c) for c in rx_cws]
        elif scheme == "RS15_9":
            cw15 = rs_encode(msg9)
            tx = bits_from_nibbles(cw15, 4)
            rx = apply_channel(tx, mode, rng)
            dec = rs_decode(nibbles_from_bits(rx, 4))
        else:
            raise ValueError(scheme)
        if dec != msg9:
            errs += 1
    return errs / N_MSGS


def run_self_test() -> int:
    # Verify Hamming(7,4) fixes every single-bit flip
    for n in range(16):
        cw = hamming74_encode_nibble(n)
        for bit in range(7):
            assert hamming74_decode_nibble(cw ^ (1 << bit)) == n
    # Verify RS(15,9) fixes any 3-symbol error
    msg = [1, 5, 9, 12, 3, 7, 14, 2, 11]
    cw = rs_encode(msg)
    corrupted = list(cw)
    corrupted[0] ^= 7
    corrupted[5] ^= 13
    corrupted[14] ^= 4
    assert rs_decode(corrupted) == msg
    print("[PASS] P11 coding self-test passed (Hamming74 1-bit + RS(15,9) 3-symbol correction verified).")
    return 0


def run_benchmark():
    schemes = ["Uncoded", "Repetition3", "Hamming74", "RS15_9"]
    modes = ["bsc_002", "burst_8", "bsc_008"]
    summary = {m: {} for m in modes}
    for m in modes:
        for s in schemes:
            vals = [eval_scheme(s, m, sd) for sd in SEEDS]
            summary[m][s] = {
                "fer_mean": round(statistics.mean(vals), 5),
                "fer_std": round(statistics.stdev(vals), 5),
            }

    unc_02 = summary["bsc_002"]["Uncoded"]["fer_mean"]
    rs_02 = summary["bsc_002"]["RS15_9"]["fer_mean"]
    red_02 = (unc_02 - rs_02) / max(unc_02, 1e-9) * 100.0
    h1 = (red_02 >= 80.0) and (9 / 15 > 1 / 3)

    ham_b = summary["burst_8"]["Hamming74"]["fer_mean"]
    rs_b = summary["burst_8"]["RS15_9"]["fer_mean"]
    h2 = (rs_b <= 0.05) and (ham_b >= 10.0 * max(rs_b, 1e-4))

    rep_08 = summary["bsc_008"]["Repetition3"]["fer_mean"]
    rs_08 = summary["bsc_008"]["RS15_9"]["fer_mean"]
    h3 = rs_08 < rep_08

    if h1 and h2 and h3:
        verdict = "成立 (Supported)"
    elif h1 or h2 or h3:
        verdict = "部分成立 (Partially Supported)"
    else:
        verdict = "已否证 (Falsified)"

    res = {
        "batch_id": "20261230-gem-27b4",
        "project_id": "error-correct-hamming-crc-reed-solomon-lab--gem27b4--p11",
        "seeds": SEEDS,
        "messages_per_seed": N_MSGS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_rs_bsc002_reduction_pct": round(red_02, 2),
            "H1_pass": h1,
            "H2_rs_burst8_fer": rs_b,
            "H2_hamming_burst8_fer": ham_b,
            "H2_pass": h2,
            "H3_rs_bsc008_fer": rs_08,
            "H3_rep3_bsc008_fer": rep_08,
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    titles = ["Random BSC (p=0.02)", "8-Bit Burst Error", "Heavy BSC (p=0.08)"]
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    for ax, m, t in zip(axes, modes, titles):
        means = [summary[m][s]["fer_mean"] for s in schemes]
        stds = [summary[m][s]["fer_std"] for s in schemes]
        bars = ax.bar(schemes, means, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_title(t, fontsize=11, fontweight="bold")
        ax.set_ylabel("Frame Error Rate (FER)")
        ax.set_ylim(0, 1.12)
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", rotation=18)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle("Error-Correcting Codes Benchmark (12 Seeds, 400 Frames/Seed)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P11] Verdict={verdict} | H1={h1} ({red_02:.1f}%) H2={h2} (RS={rs_b:.3f} vs Ham={ham_b:.3f}) H3={h3} (RS={rs_08:.3f} vs Rep3={rep_08:.3f})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
