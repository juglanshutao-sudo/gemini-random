#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 70 P15): Baillie-PSW vs Deterministic Miller-Rabin vs Base-2 MR vs Fermat."""
from __future__ import annotations
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(7015, 7027))  # 12 seeds
T_CRIT_11 = 2.201

# Known Carmichael numbers & base-2 strong pseudoprimes (all composite!)
ADVERSARIAL_COMPOSITES = [
    561, 1105, 1729, 2047, 2465, 2821, 3277, 4033, 4681, 6601,
    8321, 8911, 10585, 15841, 29341, 41041, 46657, 52633, 62745,
    63973, 75361, 101101, 115921, 126217, 162401, 172081, 188461,
    252601, 278545, 294409, 314821, 334153, 340561, 399001, 410041,
    341550071728321,
]

SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]


def fermat_b2(n: int) -> bool:
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    return pow(2, n - 1, n) == 1


def _mr_witness(a: int, n: int, d: int, s: int) -> bool:
    x = pow(a, d, n)
    if x == 1 or x == n - 1:
        return False
    for _ in range(s - 1):
        x = (x * x) % n
        if x == n - 1:
            return False
    return True


def miller_rabin_b2(n: int) -> bool:
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    return not _mr_witness(2, n, d, s)


def miller_rabin_det64(n: int) -> bool:
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if a % n == 0:
            continue
        if _mr_witness(a % n, n, d, s):
            return False
    return True


def _jacobi(a: int, n: int) -> int:
    a %= n
    res = 1
    while a != 0:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5):
                res = -res
        a, n = n, a
        if a % 4 == 3 and n % 4 == 3:
            res = -res
        a %= n
    return res if n == 1 else 0


def _strong_lucas_prp(n: int) -> bool:
    # Selfridge's Method A: first D in 5, -7, 9, -11, ... with Jacobi(D, n) == -1
    r = math.isqrt(n)
    if r * r == n:
        return False
    d = 5
    while True:
        j = _jacobi(d, n)
        if j == 0 and abs(d) < n:
            return False
        if j == -1:
            break
        d = -d - 2 if d > 0 else -d + 2
    q = (1 - d) // 4
    # Factor n + 1 = m * 2^s
    m, s = n + 1, 0
    while m % 2 == 0:
        m //= 2
        s += 1
    # Compute U_m, V_m mod n using binary ladder
    u, v = 1, 1
    qk = q % n
    inv2 = (n + 1) // 2
    for bit in bin(m)[3:]:
        u = (u * v) % n
        v = (v * v - 2 * qk) % n
        qk = (qk * qk) % n
        if bit == "1":
            u_new = (u + v) * inv2 % n
            v_new = (d * u + v) * inv2 % n
            u, v = u_new, v_new
            qk = (qk * q) % n
    if u == 0 or v == 0:
        return True
    for _ in range(s - 1):
        v = (v * v - 2 * qk) % n
        qk = (qk * qk) % n
        if v == 0:
            return True
    return False


def baillie_psw(n: int) -> bool:
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    if _mr_witness(2, n, d, s):
        return False
    return _strong_lucas_prp(n)


def paired_t(a: list[float], b: list[float]) -> dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    md = sum(diffs) / n
    var = sum((d - md) ** 2 for d in diffs) / (n - 1)
    sd = math.sqrt(var)
    t_val = 0.0 if (sd == 0.0 and md == 0.0) else ((1e9 if md > 0 else -1e9) if sd == 0.0 else md / (sd / math.sqrt(n)))
    return {"mean_diff": md, "sd_diff": sd, "t_stat": t_val, "df": n - 1, "significant": abs(t_val) > T_CRIT_11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    algos = {
        "baillie_psw": baillie_psw,
        "mr_det64": miller_rabin_det64,
        "mr_base2": miller_rabin_b2,
        "fermat_b2": fermat_b2,
    }

    # 1. Adversarial composite false-positive rate
    adv_fp = {k: sum(1 for x in ADVERSARIAL_COMPOSITES if fn(x)) for k, fn in algos.items()}
    adv_fpr_pct = {k: (v / len(ADVERSARIAL_COMPOSITES)) * 100.0 for k, v in adv_fp.items()}

    # 2. 12-seed throughput & accuracy on random 48-bit odd integers (1500 per seed)
    n_batch = 1500
    times: dict[str, list[float]] = {k: [] for k in algos}
    rand_fp: dict[str, int] = {k: 0 for k in algos}
    for seed in SEEDS:
        rng = random.Random(seed)
        nums = [rng.randrange(1 << 46, 1 << 48) | 1 for _ in range(n_batch)]
        truth = [miller_rabin_det64(x) for x in nums]
        for name, fn in algos.items():
            t0 = time.perf_counter()
            preds = [fn(x) for x in nums]
            times[name].append((time.perf_counter() - t0) * 1000.0)
            for p, tr in zip(preds, truth):
                if p and not tr:
                    rand_fp[name] += 1
                if not p and tr:
                    raise AssertionError(f"{name} produced false negative!")

    mean_ms = {k: sum(times[k]) / len(times[k]) for k in algos}
    t_mr7_vs_bpsw = paired_t(times["mr_det64"], times["baillie_psw"])
    bpsw_zero_fp = (adv_fp["baillie_psw"] == 0 and rand_fp["baillie_psw"] == 0)
    bpsw_faster = mean_ms["baillie_psw"] < mean_ms["mr_det64"] and t_mr7_vs_bpsw["significant"]
    if bpsw_zero_fp and bpsw_faster:
        verdict = "成立"
    elif bpsw_zero_fp:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "seeds": SEEDS,
        "batch_size_48bit": n_batch,
        "adversarial_count": len(ADVERSARIAL_COMPOSITES),
        "adversarial_fp_count": adv_fp,
        "adversarial_fpr_pct": adv_fpr_pct,
        "random_48bit_fp_count": rand_fp,
        "mean_runtime_ms": mean_ms,
        "mr_det64_minus_bpsw_ms": t_mr7_vs_bpsw,
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.3), dpi=150)
    order = ["baillie_psw", "mr_det64", "mr_base2", "fermat_b2"]
    lbls = ["Baillie-PSW", "MR-Det64\n(7 bases)", "MR-Base2", "Fermat-Base2"]
    cols = ["#0284c7", "#10b981", "#f59e0b", "#e11d48"]

    f_vals = [adv_fpr_pct[k] for k in order]
    b1 = ax1.bar(lbls, f_vals, color=cols, width=0.52)
    for b, v in zip(b1, f_vals):
        ax1.text(b.get_x() + b.get_width()/2, v + 1.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=9)
    ax1.set_title(f"Adversarial Carmichael/PSP False Positives (n={len(ADVERSARIAL_COMPOSITES)})")
    ax1.set_ylabel("False Positive Rate (%)")
    ax1.set_ylim(0, 115)
    ax1.grid(True, axis="y", alpha=0.3)

    t_vals = [mean_ms[k] for k in order]
    b2 = ax2.bar(lbls, t_vals, color=cols, width=0.52)
    for b, v in zip(b2, t_vals):
        ax2.text(b.get_x() + b.get_width()/2, v + max(t_vals)*0.03, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9)
    ax2.set_title("48-bit Odd Batch Runtime (1500 nums, 12 seeds)")
    ax2.set_ylabel("Mean Runtime (ms)")
    ax2.set_ylim(0, max(t_vals) * 1.25)
    ax2.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_dir / "results_chart.png")
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict}, adv_fp={adv_fp}, ms(bpsw/mr7/mr2/fermat)={mean_ms['baillie_psw']:.2f}/{mean_ms['mr_det64']:.2f}/{mean_ms['mr_base2']:.2f}/{mean_ms['fermat_b2']:.2f}")


if __name__ == "__main__":
    main()
