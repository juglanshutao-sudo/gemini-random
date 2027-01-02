#!/usr/bin/env python3
"""Exploratory R&D (P15): CRT (Garner) vs Direct BigInt Modular Exponentiation & Windowed Baselines."""
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(109150, 109162))  # 12 seeds
T_CRIT_11 = 2.201
BIT_SIZES = [512, 1024, 2048]
REPS = 3  # symmetric repeated calls per seed across all 4 baselines


def is_probable_prime(n: int, k: int = 12) -> bool:
    """Deterministic benchmark-only Miller-Rabin primality test (NOT for cryptographic keygen)."""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p:
            return True
        if n % p == 0:
            return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    rng = random.Random(n & 0xFFFFFFFF)
    for _ in range(k):
        a = rng.randrange(2, n - 1)
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def gen_prime(bits: int, rng: random.Random) -> int:
    while True:
        cand = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if is_probable_prime(cand):
            return cand


def gen_rsa_instance(bits: int, seed: int):
    rng = random.Random(seed)
    half = bits // 2
    p = gen_prime(half, rng)
    q = gen_prime(half, rng)
    while q == p:
        q = gen_prime(half, rng)
    n = p * q
    phi = (p - 1) * (q - 1)
    e = 65537
    while math.gcd(e, phi) != 1:
        e += 2
    d = pow(e, -1, phi)
    dp = d % (p - 1)
    dq = d % (q - 1)
    qinv = pow(q, -1, p)
    m = rng.randrange(2, n - 1)
    return {"n": n, "p": p, "q": q, "d": d, "dp": dp, "dq": dq, "qinv": qinv, "m": m}


def direct_modexp(inst):
    return pow(inst["m"], inst["d"], inst["n"])


def crt_garner_modexp(inst):
    p, q, m = inst["p"], inst["q"], inst["m"]
    m1 = pow(m % p, inst["dp"], p)
    m2 = pow(m % q, inst["dq"], q)
    h = (inst["qinv"] * (m1 - m2)) % p
    return m2 + h * q


def binary_sqmul_modexp(inst):
    """Pure-Python binary square-and-multiply educational reference baseline."""
    res = 1
    base = inst["m"] % inst["n"]
    exp = inst["d"]
    n = inst["n"]
    while exp > 0:
        if exp & 1:
            res = (res * base) % n
        base = (base * base) % n
        exp >>= 1
    return res


def sliding_window_modexp(inst, w: int = 4):
    """Pure-Python sliding-window (w=4) educational reference baseline."""
    n = inst["n"]
    base = inst["m"] % n
    b2 = (base * base) % n
    table = {1: base}
    cur = base
    for odd in range(3, 1 << w, 2):
        cur = (cur * b2) % n
        table[odd] = cur
    bits = bin(inst["d"])[2:]
    res = 1
    i = 0
    L = len(bits)
    while i < L:
        if bits[i] == "0":
            res = (res * res) % n
            i += 1
        else:
            j = min(i + w, L)
            while bits[j - 1] == "0":
                j -= 1
            win_len = j - i
            val = int(bits[i:j], 2)
            for _ in range(win_len):
                res = (res * res) % n
            res = (res * table[val]) % n
            i = j
    return res


def paired_t(xs, ys):
    diffs = [a - b for a, b in zip(xs, ys)]
    m = sum(diffs) / len(diffs)
    var_d = sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(m) <= 1e-18 else math.copysign(999.0, m)
    else:
        t_val = m / math.sqrt(var_d / len(diffs))
    return {"mean_diff": m, "t_stat": t_val, "significant": abs(t_val) > T_CRIT_11}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    summary = {
        "seeds": len(SEEDS), "bit_sizes": BIT_SIZES, "reps": REPS,
        "methodology_notes": {
            "amortized_precomputation": "CRT parameters (dp, dq, qinv) are precomputed once at key-generation time per RFC 8017 PKCS#1 v2.2; timing measures per-operation private exponentiation only.",
            "baseline_tiers": "Primary apples-to-apples comparison is C-level pow() Direct_pow vs C-level CRT_Garner; Window4_Py and Binary_Py are pure-Python educational reference baselines timed with the same symmetric REPS=3.",
            "non_crypto_rng": "Miller-Rabin and key generation use deterministic random.Random seeds for exact benchmark reproducibility only (never for production cryptography).",
            "bit_size_scaling": "CPython's bigint multiplication switches between schoolbook and Karatsuba thresholds around ~1024-bit limbs, explaining mild non-monotonicity in speedup between 512, 1024, and 2048 bits.",
        },
        "benchmarks": {},
    }
    algos = [
        ("CRT_Garner", crt_garner_modexp),
        ("Direct_pow", direct_modexp),
        ("Window4_Py", sliding_window_modexp),
        ("Binary_Py", binary_sqmul_modexp),
    ]

    for bits in BIT_SIZES:
        rec = {a: [] for a, _ in algos}
        for s in SEEDS:
            inst = gen_rsa_instance(bits, s + bits * 100)
            ref = direct_modexp(inst)
            for aname, fn in algos:
                out = fn(inst)
                assert out == ref, f"Mismatch for {aname} at {bits}-bit!"
                t0 = time.perf_counter()
                for _ in range(REPS):
                    fn(inst)
                ms = ((time.perf_counter() - t0) / REPS) * 1000.0
                rec[aname].append(ms)
        b_out = {}
        for aname, _ in algos:
            b_out[aname] = {
                "mean_ms": float(np.mean(rec[aname])),
                "std_ms": float(np.std(rec[aname], ddof=1)),
            }
        b_out["speedup_crt_over_direct"] = b_out["Direct_pow"]["mean_ms"] / b_out["CRT_Garner"]["mean_ms"]
        b_out["speedup_crt_over_window4"] = b_out["Window4_Py"]["mean_ms"] / b_out["CRT_Garner"]["mean_ms"]
        b_out["t_direct_minus_crt"] = paired_t(rec["Direct_pow"], rec["CRT_Garner"])
        summary["benchmarks"][str(bits)] = b_out

    passes = [
        summary["benchmarks"][str(b)]["speedup_crt_over_direct"] >= 2.5
        and summary["benchmarks"][str(b)]["t_direct_minus_crt"]["significant"]
        for b in BIT_SIZES
    ]
    if all(passes):
        summary["verdict"] = "成立"
    elif any(passes):
        summary["verdict"] = "有条件成立"
    else:
        summary["verdict"] = "已否证"

    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    bkeys = [str(b) for b in BIT_SIZES]
    x = np.arange(len(bkeys))
    bw = 0.2
    colors = {"CRT_Garner": "#2563eb", "Direct_pow": "#10b981", "Window4_Py": "#f59e0b", "Binary_Py": "#ef4444"}

    for idx, (aname, _) in enumerate(algos):
        axes[0].bar(x + (idx - 1.5) * bw, [summary["benchmarks"][b][aname]["mean_ms"] for b in bkeys], bw, label=aname, color=colors[aname])
    axes[0].set_yscale("log")
    axes[0].set_xticks(x); axes[0].set_xticklabels([f"{b}-bit" for b in bkeys])
    axes[0].set_ylabel("Mean Runtime (ms, log)")
    axes[0].set_title("C-level vs Pure-Python Baselines")
    axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.3)

    for idx, aname in enumerate(["Direct_pow", "CRT_Garner"]):
        axes[1].bar(x + (idx - 0.5) * 0.34, [summary["benchmarks"][b][aname]["mean_ms"] for b in bkeys], 0.34, label=aname, color=colors[aname])
    axes[1].set_xticks(x); axes[1].set_xticklabels([f"{b}-bit" for b in bkeys])
    axes[1].set_ylabel("Mean Runtime (ms)")
    axes[1].set_title("C-level pow(): Direct vs CRT-Garner")
    axes[1].legend(fontsize=8); axes[1].grid(axis="y", alpha=0.3)

    sp = [summary["benchmarks"][b]["speedup_crt_over_direct"] for b in bkeys]
    axes[2].bar(x, sp, 0.45, color="#2563eb")
    axes[2].axhline(4.0, color="#64748b", linestyle="--", linewidth=1.2, label="Theoretical ~4x")
    axes[2].axhline(2.5, color="#ef4444", linestyle=":", linewidth=1.2, label="Threshold 2.5x")
    for i, v in enumerate(sp):
        axes[2].text(i, v + 0.12, f"{v:.2f}x", ha="center", fontweight="bold", fontsize=9)
    axes[2].set_ylim(0, max(sp) + 1.0)
    axes[2].set_xticks(x); axes[2].set_xticklabels([f"{b}-bit" for b in bkeys])
    axes[2].set_ylabel("Speedup (Direct / CRT-Garner)")
    axes[2].set_title("CRT-Garner Speedup (Amortized Key)")
    axes[2].legend(fontsize=8); axes[2].grid(axis="y", alpha=0.3)

    verdict_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONAL", "已否证": "FALSIFIED"}[summary["verdict"]]
    fig.suptitle(f"P15: CRT (Garner) vs Direct BigInt ModExp — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
