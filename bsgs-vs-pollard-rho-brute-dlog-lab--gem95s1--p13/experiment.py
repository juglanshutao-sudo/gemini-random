#!/usr/bin/env python3
"""12-seed Exploratory R&D: BSGS vs Pollard's Rho & Brute-Force Discrete Logarithm (V3)."""
import json, math, os, random, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(951301, 951313))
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


def is_prime(n):
    if n < 2:
        return False
    for d in range(2, int(n**0.5) + 1):
        if n % d == 0:
            return False
    return True


def safe_prime_near(start):
    q = start // 2
    if q % 2 == 0:
        q += 1
    while True:
        if is_prime(q) and is_prime(2*q + 1):
            p = 2*q + 1
            for g in range(2, 50):
                if pow(g, 2, p) != 1 and pow(g, q, p) != 1:
                    return p, g, p - 1
        q += 2


def dlog_brute(g, h, p):
    cur = 1
    for x in range(p - 1):
        if cur == h:
            return x, x + 1, 1
        cur = (cur * g) % p
    return -1, p - 1, 1


def dlog_bsgs(g, h, p):
    m = math.isqrt(p - 1) + 1
    table = {}
    cur = 1
    muls = 0
    for j in range(m):
        if cur not in table:
            table[cur] = j
        cur = (cur * g) % p
        muls += 1
    factor, pm = pow_counted(g, p - 1 - m, p)
    muls += pm
    gamma = h
    for i in range(m + 1):
        if gamma in table:
            return i * m + table[gamma], muls, len(table)
        gamma = (gamma * factor) % p
        muls += 1
    return -1, muls, len(table)


def dlog_pollard_rho(g, h, p, order, rng):
    muls = 0
    for _ in range(40):
        a0 = rng.randrange(order)
        b0 = rng.randrange(order)

        def step(x, a, b):
            nonlocal muls
            muls += 1
            r = x % 3
            if r == 0:
                return (x * x) % p, (2 * a) % order, (2 * b) % order
            elif r == 1:
                return (x * g) % p, (a + 1) % order, b
            else:
                return (x * h) % p, a, (b + 1) % order

        ga, ma = pow_counted(g, a0, p)
        hb, mb = pow_counted(h, b0, p)
        x0 = (ga * hb) % p
        muls += ma + mb + 1
        xt, at, bt = step(x0, a0, b0)
        xh, ah, bh = step(*step(x0, a0, b0))
        while xt != xh:
            xt, at, bt = step(xt, at, bt)
            xh, ah, bh = step(*step(xh, ah, bh))
        num = (at - ah) % order
        den = (bh - bt) % order
        d = math.gcd(den, order)
        if d == 0 or num % d != 0 or d > 256:
            continue
        ord_r = order // d
        inv = pow(den // d, -1, ord_r)
        x_base = ((num // d) * inv) % ord_r
        for k in range(d):
            cand = x_base + k * ord_r
            chk, mc = pow_counted(g, cand, p)
            muls += mc
            if chk == h:
                return cand, muls, 6
    return -1, muls, 6


def main():
    r1_bsgs, r1_rho, r1_brute = [], [], []
    r2_bsgs, r2_brute = [], []
    r3_bsgs_mem, r3_rho_mem = [], []

    for idx, s in enumerate(SEEDS):
        rng = random.Random(s)
        p, g, order = safe_prime_near(180000 + idx * 4500)
        # Sample x uniformly across full [1, order - 1]
        x_uni = rng.randint(1, order - 1)
        h_uni = pow(g, x_uni, p)

        xb, mb, mem_b = dlog_bsgs(g, h_uni, p)
        xr, mr, mem_r = dlog_pollard_rho(g, h_uni, p, order, random.Random(s * 7))
        xf, mf, _ = dlog_brute(g, h_uni, p)
        assert xb == x_uni and xr == x_uni and xf == x_uni

        r1_bsgs.append(mb)
        r1_rho.append(mr)
        r1_brute.append(mf)
        r3_bsgs_mem.append(mem_b)
        r3_rho_mem.append(mem_r)

        x_small = rng.randint(10, 120)
        h_small = pow(g, x_small, p)
        xs_b, ms_b, _ = dlog_bsgs(g, h_small, p)
        xs_f, ms_f, _ = dlog_brute(g, h_small, p)
        assert xs_b == x_small and xs_f == x_small
        r2_bsgs.append(ms_b)
        r2_brute.append(ms_f)

    t_r1_bsgs_vs_brute = paired_t(r1_brute, r1_bsgs)
    t_r1_bsgs_vs_rho = paired_t(r1_rho, r1_bsgs)
    t_r2_brute_vs_bsgs = paired_t(r2_bsgs, r2_brute)
    t_r3_rho_mem = paired_t(r3_bsgs_mem, r3_rho_mem)

    verdict = "有条件成立" if (t_r1_bsgs_vs_brute[2] > T_CRIT and t_r2_brute_vs_bsgs[2] > T_CRIT and t_r3_rho_mem[2] > T_CRIT) else "部分成立"
    results = {
        "seeds": SEEDS,
        "regime1_uniform_muls": {
            "bsgs": {"mean": round(statistics.mean(r1_bsgs), 1), "std": round(statistics.stdev(r1_bsgs), 1)},
            "pollard_rho": {"mean": round(statistics.mean(r1_rho), 1), "std": round(statistics.stdev(r1_rho), 1)},
            "brute": {"mean": round(statistics.mean(r1_brute), 1), "std": round(statistics.stdev(r1_brute), 1)},
        },
        "regime2_small_exp_muls": {
            "bsgs": {"mean": round(statistics.mean(r2_bsgs), 1), "std": round(statistics.stdev(r2_bsgs), 1)},
            "brute": {"mean": round(statistics.mean(r2_brute), 1), "std": round(statistics.stdev(r2_brute), 1)},
        },
        "regime3_memory_entries": {
            "bsgs": {"mean": round(statistics.mean(r3_bsgs_mem), 1), "std": round(statistics.stdev(r3_bsgs_mem), 1)},
            "pollard_rho": {"mean": round(statistics.mean(r3_rho_mem), 1), "std": round(statistics.stdev(r3_rho_mem), 1)},
        },
        "tests": {
            "r1_brute_gt_bsgs_t": round(t_r1_bsgs_vs_brute[2], 3),
            "r1_rho_gt_bsgs_t": round(t_r1_bsgs_vs_rho[2], 3),
            "r2_bsgs_gt_brute_t": round(t_r2_brute_vs_bsgs[2], 3),
            "r3_bsgs_mem_gt_rho_t": round(t_r3_rho_mem[2], 3),
            "t_crit_df11": T_CRIT
        },
        "verdict": verdict
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    axes[0].bar(["BSGS", "Pollard Rho", "Brute Force"], [results["regime1_uniform_muls"][k]["mean"] for k in ("bsgs","pollard_rho","brute")],
                yerr=[results["regime1_uniform_muls"][k]["std"] for k in ("bsgs","pollard_rho","brute")], capsize=4, color=["#2563eb","#10b981","#ef4444"])
    axes[0].set_yscale("log")
    axes[0].set_title("Regime 1: Uniform DLog Group Muls (Log)")
    axes[0].set_ylabel("Modular Multiplications (incl. pow)")

    axes[1].bar(["BSGS", "Brute Force"], [results["regime2_small_exp_muls"]["bsgs"]["mean"], results["regime2_small_exp_muls"]["brute"]["mean"]],
                yerr=[results["regime2_small_exp_muls"]["bsgs"]["std"], results["regime2_small_exp_muls"]["brute"]["std"]], capsize=4, color=["#2563eb","#ef4444"])
    axes[1].set_title("Regime 2: Small-Exponent x<=120 Muls")
    axes[1].set_ylabel("Modular Multiplications")

    axes[2].bar(["BSGS O(sqrt(p))", "Pollard Rho O(1)"], [results["regime3_memory_entries"]["bsgs"]["mean"], results["regime3_memory_entries"]["pollard_rho"]["mean"]],
                yerr=[results["regime3_memory_entries"]["bsgs"]["std"], results["regime3_memory_entries"]["pollard_rho"]["std"]], capsize=4, color=["#2563eb","#10b981"])
    axes[2].set_title("Regime 3: Peak State Entries Stored")
    axes[2].set_ylabel("Table / Register Entries")

    fig.suptitle(f"BSGS vs Pollard's Rho & Brute-Force Discrete Log (12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    print("P13 DONE (V3):", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
