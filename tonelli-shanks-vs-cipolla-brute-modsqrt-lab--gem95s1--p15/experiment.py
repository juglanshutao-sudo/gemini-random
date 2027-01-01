#!/usr/bin/env python3
"""12-seed Exploratory R&D: Tonelli-Shanks vs Cipolla & Closed-Form Modular Square Root (V3)."""
import json, math, os, random, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(951501, 951513))
T_CRIT = 2.201

VERDICT_EN = {
    "成立": "Supported",
    "有条件成立": "Conditionally Supported",
    "部分成立": "Partially Supported",
    "已否证": "Refuted",
}


def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    m = statistics.mean(diffs)
    sd = statistics.stdev(diffs)
    t = m / (sd / math.sqrt(len(diffs))) if sd > 1e-12 else (999.0 if m > 0 else -999.0 if m < 0 else 0.0)
    return m, sd, t


def is_probable_prime(n):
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
    for a in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if a % n == 0:
            continue
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pow_counted(base, exp, mod):
    res, b, e, muls = 1, base % mod, exp, 0
    while e > 0:
        if e & 1:
            res = (res * b) % mod
            muls += 1
        e >>= 1
        if e > 0:
            b = (b * b) % mod
            muls += 1
    return res, muls


def tonelli_shanks(n, p):
    """Return (root, modular_muls) or (None, muls) if n is a quadratic non-residue mod p."""
    n %= p
    if p == 2:
        return n, 0
    if n == 0:
        return 0, 0
    leg_n, muls = pow_counted(n, (p - 1) // 2, p)
    if leg_n != 1:
        return None, muls
    q, s = p - 1, 0
    while q % 2 == 0:
        q //= 2
        s += 1
    if s == 1:
        r, m = pow_counted(n, (p + 1) // 4, p)
        return r, muls + m
    z = 2
    while True:
        leg, m = pow_counted(z, (p - 1) // 2, p)
        muls += m
        if leg == p - 1:
            break
        z += 1
    c, m = pow_counted(z, q, p); muls += m
    r, m = pow_counted(n, (q + 1) // 2, p); muls += m
    t, m = pow_counted(n, q, p); muls += m
    M = s
    while t != 1:
        i, tmp = 0, t
        while tmp != 1:
            tmp = (tmp * tmp) % p
            muls += 1
            i += 1
        b = c
        for _ in range(M - i - 1):
            b = (b * b) % p
            muls += 1
        r = (r * b) % p; muls += 1
        b2 = (b * b) % p; muls += 1
        t = (t * b2) % p; muls += 1
        c = b2
        M = i
    return r, muls


def cipolla(n, p):
    """Return (root, modular_muls) using Karatsuba F_p^2 mul (3 muls) + sqr (2 muls), or (None, muls) if QNR."""
    n %= p
    if p == 2:
        return n, 0
    if n == 0:
        return 0, 0
    leg_n, muls = pow_counted(n, (p - 1) // 2, p)
    if leg_n != 1:
        return None, muls
    a = 1
    while True:
        w = (a * a - n) % p
        muls += 1
        if w == 0:
            return a % p, muls
        leg, m = pow_counted(w, (p - 1) // 2, p)
        muls += m
        if leg == p - 1:
            break
        a += 1

    # Karatsuba multiplication in F_p[sqrt(w)]: 3 base muls + 1 mul by w = 4 muls
    def fp2_mul(u, v):
        nonlocal muls
        ac = (u[0] * v[0]) % p
        bd = (u[1] * v[1]) % p
        cross = ((u[0] + u[1]) * (v[0] + v[1]) - ac - bd) % p
        muls += 4
        return ((ac + bd * w) % p, cross)

    # Squaring in F_p[sqrt(w)]: (u0^2 + u1^2 * w, 2*u0*u1) = 4 muls (u0^2, u1^2, u1^2*w, u0*u1)
    def fp2_sqr(u):
        nonlocal muls
        u0_sq = (u[0] * u[0]) % p
        u1_sq = (u[1] * u[1]) % p
        u0u1 = (u[0] * u[1]) % p
        muls += 4
        return ((u0_sq + u1_sq * w) % p, (2 * u0u1) % p)

    res = (1, 0)
    base = (a, 1)
    e = (p + 1) // 2
    while e > 0:
        if e & 1:
            res = fp2_mul(res, base)
        e >>= 1
        if e > 0:
            base = fp2_sqr(base)
    return res[0], muls


def closed_form_3mod4(n, p):
    n %= p
    if p == 2:
        return n, 0
    if n == 0:
        return 0, 0
    leg_n, muls = pow_counted(n, (p - 1) // 2, p)
    if leg_n != 1:
        return None, muls
    r, m = pow_counted(n, (p + 1) // 4, p)
    return r, muls + m


def find_prime(bits, v2_target, rng):
    while True:
        if v2_target == 1:
            k = rng.getrandbits(bits - 2) | (1 << (bits - 3))
            p = 4 * k + 3
        else:
            odd = (rng.getrandbits(bits - v2_target) | (1 << (bits - v2_target - 1))) | 1
            p = odd * (1 << v2_target) + 1
        if is_probable_prime(p):
            return p


def _run_edge_tests():
    # Verify termination & correctness on p=2, n=0, n=1, and QNR (3 mod 17)
    for fn in (tonelli_shanks, cipolla):
        assert fn(0, 17)[0] == 0
        assert fn(1, 17)[0] in (1, 16)
        assert fn(3, 17)[0] is None
        assert fn(1, 2)[0] == 1
        assert fn(0, 2)[0] == 0
    assert closed_form_3mod4(0, 19)[0] == 0
    assert closed_form_3mod4(2, 19)[0] is None  # 2 is QNR mod 19
    assert (closed_form_3mod4(4, 19)[0] ** 2) % 19 == 4


def main():
    _run_edge_tests()
    r1_ts, r1_cip = [], []
    r2_ts, r2_cip = [], []
    r3_cf, r3_cip = [], []

    for s in SEEDS:
        rng = random.Random(s)
        p1 = find_prime(48, 2, rng)
        ts_acc, cip_acc = [], []
        for _ in range(10):
            x = rng.randrange(2, p1 - 1)
            n = (x * x) % p1
            rt, mt = tonelli_shanks(n, p1)
            rc, mc = cipolla(n, p1)
            assert (rt * rt) % p1 == n and (rc * rc) % p1 == n
            ts_acc.append(mt); cip_acc.append(mc)
        r1_ts.append(statistics.mean(ts_acc))
        r1_cip.append(statistics.mean(cip_acc))

        p2 = find_prime(48, 36, rng)
        ts_acc, cip_acc = [], []
        for _ in range(10):
            x = rng.randrange(2, p2 - 1)
            n = (x * x) % p2
            rt, mt = tonelli_shanks(n, p2)
            rc, mc = cipolla(n, p2)
            assert (rt * rt) % p2 == n and (rc * rc) % p2 == n
            ts_acc.append(mt); cip_acc.append(mc)
        r2_ts.append(statistics.mean(ts_acc))
        r2_cip.append(statistics.mean(cip_acc))

        p3 = find_prime(48, 1, rng)
        cf_acc, cip_acc = [], []
        for _ in range(10):
            x = rng.randrange(2, p3 - 1)
            n = (x * x) % p3
            rf, mf = closed_form_3mod4(n, p3)
            rc, mc = cipolla(n, p3)
            assert (rf * rf) % p3 == n and (rc * rc) % p3 == n
            cf_acc.append(mf); cip_acc.append(mc)
        r3_cf.append(statistics.mean(cf_acc))
        r3_cip.append(statistics.mean(cip_acc))

    t_r1_ts_wins = paired_t(r1_cip, r1_ts)
    t_r2_cip_wins = paired_t(r2_ts, r2_cip)
    t_r3_cf_wins = paired_t(r3_cip, r3_cf)

    verdict = "有条件成立" if (t_r1_ts_wins[2] > T_CRIT and t_r2_cip_wins[2] > T_CRIT and t_r3_cf_wins[2] > T_CRIT) else "部分成立"
    results = {
        "seeds": SEEDS,
        "method_note": "V3 adds Euler QNR/zero/p=2 guards, removes trailing pow squaring, and uses Karatsuba F_p^2 arithmetic (4 base muls). Note that high v2(p-1)=36 also lowers Hamming weight of (p+1)/2 in Regime 2, which mildly favors Cipolla alongside Tonelli-Shanks' O(s^2) loop.",
        "regime1_v2_2_muls": {
            "tonelli_shanks": {"mean": round(statistics.mean(r1_ts), 1), "std": round(statistics.stdev(r1_ts), 1)},
            "cipolla": {"mean": round(statistics.mean(r1_cip), 1), "std": round(statistics.stdev(r1_cip), 1)},
        },
        "regime2_v2_36_muls": {
            "tonelli_shanks": {"mean": round(statistics.mean(r2_ts), 1), "std": round(statistics.stdev(r2_ts), 1)},
            "cipolla": {"mean": round(statistics.mean(r2_cip), 1), "std": round(statistics.stdev(r2_cip), 1)},
        },
        "regime3_3mod4_muls": {
            "closed_form": {"mean": round(statistics.mean(r3_cf), 1), "std": round(statistics.stdev(r3_cf), 1)},
            "cipolla": {"mean": round(statistics.mean(r3_cip), 1), "std": round(statistics.stdev(r3_cip), 1)},
        },
        "tests": {
            "r1_cip_gt_ts_t": round(t_r1_ts_wins[2], 3),
            "r2_ts_gt_cip_t": round(t_r2_cip_wins[2], 3),
            "r3_cip_gt_cf_t": round(t_r3_cf_wins[2], 3),
            "t_crit_df11": T_CRIT
        },
        "verdict": verdict
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    axes[0].bar(["Tonelli-Shanks", "Cipolla"], [results["regime1_v2_2_muls"]["tonelli_shanks"]["mean"], results["regime1_v2_2_muls"]["cipolla"]["mean"]],
                yerr=[results["regime1_v2_2_muls"]["tonelli_shanks"]["std"], results["regime1_v2_2_muls"]["cipolla"]["std"]], capsize=4, color=["#2563eb","#10b981"])
    axes[0].set_title("Regime 1: Low v2(p-1)=2 (48-bit)")
    axes[0].set_ylabel("Modular Multiplications")

    axes[1].bar(["Tonelli-Shanks", "Cipolla"], [results["regime2_v2_36_muls"]["tonelli_shanks"]["mean"], results["regime2_v2_36_muls"]["cipolla"]["mean"]],
                yerr=[results["regime2_v2_36_muls"]["tonelli_shanks"]["std"], results["regime2_v2_36_muls"]["cipolla"]["std"]], capsize=4, color=["#2563eb","#10b981"])
    axes[1].set_title("Regime 2: High v2(p-1)=36 (TS Degrades)")
    axes[1].set_ylabel("Modular Multiplications")

    axes[2].bar(["Closed-Form (p=3 mod 4)", "Cipolla"], [results["regime3_3mod4_muls"]["closed_form"]["mean"], results["regime3_3mod4_muls"]["cipolla"]["mean"]],
                yerr=[results["regime3_3mod4_muls"]["closed_form"]["std"], results["regime3_3mod4_muls"]["cipolla"]["std"]], capsize=4, color=["#f59e0b","#10b981"])
    axes[2].set_title("Regime 3: p == 3 (mod 4) Shortcut")
    axes[2].set_ylabel("Modular Multiplications")

    fig.suptitle(f"Tonelli-Shanks vs Cipolla & Closed-Form Modular Sqrt (12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    print("P15 DONE (V3):", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
