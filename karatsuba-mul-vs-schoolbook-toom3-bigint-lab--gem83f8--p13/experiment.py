#!/usr/bin/env python3
"""Exploratory R&D (P13): Karatsuba vs Schoolbook vs Toom-3 BigInt Multiplication Crossover in Pure Python (V3)."""
import json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(300, 312))
T_CRIT = 2.201
BASE = 10000  # 4 decimal digits per limb
KARATSUBA_CUTOFF = 8
TOOM3_CUTOFF = 48


def int_to_limbs(x):
    if x == 0:
        return [0]
    out = []
    while x > 0:
        out.append(x % BASE)
        x //= BASE
    return out


def limbs_to_int(a):
    val = 0
    for d in reversed(a):
        val = val * BASE + d
    return val


def trim(a):
    while len(a) > 1 and a[-1] == 0:
        a.pop()
    return a


def add_limbs(a, b):
    n = max(len(a), len(b))
    res = [0] * (n + 1)
    carry = 0
    for i in range(n):
        s = (a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) + carry
        res[i] = s % BASE
        carry = s // BASE
    res[n] = carry
    return trim(res)


def sub_limbs(a, b):
    res = [0] * len(a)
    borrow = 0
    for i in range(len(a)):
        d = a[i] - (b[i] if i < len(b) else 0) - borrow
        if d < 0:
            d += BASE
            borrow = 1
        else:
            borrow = 0
        res[i] = d
    return trim(res)


def schoolbook_mul(a, b):
    na, nb = len(a), len(b)
    res = [0] * (na + nb)
    for i in range(na):
        ai = a[i]
        carry = 0
        for j in range(nb):
            cur = res[i + j] + ai * b[j] + carry
            res[i + j] = cur % BASE
            carry = cur // BASE
        res[i + nb] += carry
    return trim(res)


def karatsuba_mul(a, b, cutoff=KARATSUBA_CUTOFF):
    n = max(len(a), len(b))
    if min(len(a), len(b)) <= cutoff:
        return schoolbook_mul(a, b)
    m = n // 2
    a0, a1 = a[:m] or [0], a[m:] or [0]
    b0, b1 = b[:m] or [0], b[m:] or [0]
    z0 = karatsuba_mul(a0, b0, cutoff)
    z2 = karatsuba_mul(a1, b1, cutoff)
    z1 = karatsuba_mul(add_limbs(a0, a1), add_limbs(b0, b1), cutoff)
    z1 = sub_limbs(sub_limbs(z1, z0), z2)
    res = [0] * (len(a) + len(b) + 2)
    for i, v in enumerate(z0): res[i] += v
    for i, v in enumerate(z1): res[i + m] += v
    for i, v in enumerate(z2): res[i + 2 * m] += v
    carry = 0
    for i in range(len(res)):
        s = res[i] + carry
        res[i] = s % BASE
        carry = s // BASE
    return trim(res)


def toom3_mul(a, b, cutoff=TOOM3_CUTOFF):
    # Note: interpolation uses Python arbitrary-precision ints via limbs_to_int/int_to_limbs,
    # adding O(L^2) conversion overhead in pure Python (explicitly documented in results/report).
    n = max(len(a), len(b))
    if min(len(a), len(b)) <= cutoff:
        return karatsuba_mul(a, b, KARATSUBA_CUTOFF)
    k = (n + 2) // 3
    def split3(arr):
        return (arr[:k] or [0], arr[k:2*k] or [0], arr[2*k:] or [0])
    a0, a1, a2 = split3(a)
    b0, b1, b2 = split3(b)
    def smul(sa, la, sb, lb):
        return (sa * sb, toom3_mul(la, lb, cutoff))
    def sadd(s1, l1, s2, l2):
        v = s1 * limbs_to_int(l1) + s2 * limbs_to_int(l2)
        return (1 if v >= 0 else -1, int_to_limbs(abs(v)))

    p0 = (1, a0); q0 = (1, b0)
    p1 = sadd(1, add_limbs(a0, a2), 1, a1)
    q1 = sadd(1, add_limbs(b0, b2), 1, b1)
    pm1 = sadd(1, add_limbs(a0, a2), -1, a1)
    qm1 = sadd(1, add_limbs(b0, b2), -1, b1)
    p2 = sadd(1, add_limbs(a0, add_limbs(a1, a1)), 1, add_limbs(add_limbs(a2, a2), add_limbs(a2, a2)))
    q2 = sadd(1, add_limbs(b0, add_limbs(b1, b1)), 1, add_limbs(add_limbs(b2, b2), add_limbs(b2, b2)))
    pinf = (1, a2); qinf = (1, b2)

    r0 = smul(*p0, *q0)
    r1 = smul(*p1, *q1)
    rm1 = smul(*pm1, *qm1)
    r2 = smul(*p2, *q2)
    rinf = smul(*pinf, *qinf)

    v0 = r0[0] * limbs_to_int(r0[1])
    v1 = r1[0] * limbs_to_int(r1[1])
    vm1 = rm1[0] * limbs_to_int(rm1[1])
    v2 = r2[0] * limbs_to_int(r2[1])
    vinf = rinf[0] * limbs_to_int(rinf[1])

    c0 = v0
    c4 = vinf
    c2 = (v1 + vm1) // 2 - c0 - c4
    s = (v1 - vm1) // 2
    c3 = ((v2 - c0 - 4 * c2 - 16 * c4) - 2 * s) // 6
    c1 = s - c3

    B = BASE ** k
    total = c0 + c1 * B + c2 * (B ** 2) + c3 * (B ** 3) + c4 * (B ** 4)
    return int_to_limbs(total)


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        return m, 0.0, 0.0, False
    t = m / math.sqrt(var / len(d))
    return m, math.sqrt(var), t, abs(t) > T_CRIT


def main():
    limb_sizes = [16, 48, 128, 256]  # 64, 192, 512, 1024 decimal digits
    # Warmup
    wa = [1234] * 16; wb = [5678] * 16
    schoolbook_mul(wa, wb); karatsuba_mul(wa, wb); toom3_mul(wa, wb)

    algos = [
        ("schoolbook", lambda a, b: schoolbook_mul(a, b)),
        ("karatsuba", lambda a, b: karatsuba_mul(a, b, KARATSUBA_CUTOFF)),
        ("toom3", lambda a, b: toom3_mul(a, b, TOOM3_CUTOFF)),
    ]
    results = {
        "seeds": SEEDS,
        "t_crit": T_CRIT,
        "karatsuba_cutoff": KARATSUBA_CUTOFF,
        "toom3_cutoff": TOOM3_CUTOFF,
        "toom3_note": "Toom-3 interpolation converts limb arrays to Python ints via limbs_to_int/int_to_limbs, introducing extra pure-Python conversion overhead.",
        "sizes": {},
    }
    raw_means = {}
    for L in limb_sizes:
        t_sb, t_ka, t_t3 = [], [], []
        for s in SEEDS:
            rng = random.Random(s + L)
            a = [rng.randrange(BASE) for _ in range(L)]; a[-1] = rng.randrange(1, BASE)
            b = [rng.randrange(BASE) for _ in range(L)]; b[-1] = rng.randrange(1, BASE)
            order_rng = random.Random(s * 19 + L)
            runs = {"schoolbook": [], "karatsuba": [], "toom3": []}
            outs = {}
            for _ in range(3):
                perm = list(algos)
                order_rng.shuffle(perm)
                for name, fn in perm:
                    t0 = time.perf_counter()
                    res = fn(a, b)
                    t1 = time.perf_counter()
                    runs[name].append((t1 - t0) * 1000.0)
                    outs[name] = res
            assert outs["schoolbook"] == outs["karatsuba"] == outs["toom3"], f"Mul mismatch at L={L}"
            t_sb.append(statistics.median(runs["schoolbook"]))
            t_ka.append(statistics.median(runs["karatsuba"]))
            t_t3.append(statistics.median(runs["toom3"]))

        _, _, tv_sk, sig_sk = paired_t(t_sb, t_ka)
        _, _, tv_kt, sig_kt = paired_t(t_ka, t_t3)
        raw_means[L] = (statistics.mean(t_sb), statistics.mean(t_ka), statistics.mean(t_t3))
        results["sizes"][str(L)] = {
            "decimal_digits": L * 4,
            "schoolbook_ms": round(raw_means[L][0], 3),
            "schoolbook_std": round(statistics.stdev(t_sb), 3),
            "karatsuba_ms": round(raw_means[L][1], 3),
            "karatsuba_std": round(statistics.stdev(t_ka), 3),
            "toom3_ms": round(raw_means[L][2], 3),
            "toom3_std": round(statistics.stdev(t_t3), 3),
            "speedup_ka_vs_sb": round(sum(t_sb) / sum(t_ka), 3),
            "paired_t_sb_minus_ka": round(tv_sk, 3),
            "sig_ka_vs_sb": sig_sk,
            "paired_t_ka_minus_t3": round(tv_kt, 3),
            "sig_t3_vs_ka": sig_kt,
        }

    # Unrounded crossover evaluation: Schoolbook strictly beats Karatsuba at small L=16; Karatsuba beats Schoolbook >=1.5x at L=256
    small_sb_wins = raw_means[16][0] < raw_means[16][1] and results["sizes"]["16"]["sig_ka_vs_sb"]
    large_ka_wins = results["sizes"]["256"]["speedup_ka_vs_sb"] >= 1.5 and results["sizes"]["256"]["sig_ka_vs_sb"]
    results["small_sb_wins_unrounded"] = small_sb_wins
    results["large_ka_wins"] = large_ka_wins
    results["verdict"] = "有条件成立" if (small_sb_wins and large_ka_wins) else ("成立" if large_ka_wins else "已否证")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)

    xs = [L * 4 for L in limb_sizes]
    fig, ax = plt.subplots(figsize=(8.2, 4.7), dpi=130)
    ax.errorbar(xs, [results["sizes"][str(L)]["schoolbook_ms"] for L in limb_sizes],
                yerr=[results["sizes"][str(L)]["schoolbook_std"] for L in limb_sizes],
                fmt="o-", capsize=3, label="Schoolbook O(n^2)", color="#ef4444", lw=2)
    ax.errorbar(xs, [results["sizes"][str(L)]["karatsuba_ms"] for L in limb_sizes],
                yerr=[results["sizes"][str(L)]["karatsuba_std"] for L in limb_sizes],
                fmt="s-", capsize=3, label=f"Karatsuba O(n^1.585) (cutoff={KARATSUBA_CUTOFF})", color="#2563eb", lw=2)
    ax.errorbar(xs, [results["sizes"][str(L)]["toom3_ms"] for L in limb_sizes],
                yerr=[results["sizes"][str(L)]["toom3_std"] for L in limb_sizes],
                fmt="^-", capsize=3, label="Toom-3 (pure-Py int interp)", color="#10b981", lw=2)
    ax.set_xlabel("Operand Size (Decimal Digits)")
    ax.set_ylabel("Mean Runtime (ms ± std, 12 seeds)")
    ax.set_title("BigInt Multiplication Crossover: Schoolbook vs Karatsuba vs Toom-3")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close()
    print("P13 DONE:", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
