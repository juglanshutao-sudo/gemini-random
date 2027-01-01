#!/usr/bin/env python3
"""12-seed Exploratory R&D: NTT (mod 998244353) vs Schoolbook & Float64 Complex FFT (V3)."""
import json, math, os, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MOD = 998244353
G = 3
SEEDS = list(range(951201, 951213))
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


def schoolbook_mul(a, b, mod=MOD):
    if not a or not b:
        return []
    res = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            res[i + j] = (res[i + j] + x * y) % mod
    return res


def ntt(a, invert):
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        wlen = pow(G, (MOD - 1) // length, MOD)
        if invert:
            wlen = pow(wlen, MOD - 2, MOD)
        half = length >> 1
        for i in range(0, n, length):
            w = 1
            for k in range(half):
                u = a[i + k]
                v = (a[i + k + half] * w) % MOD
                a[i + k] = (u + v) % MOD
                a[i + k + half] = (u - v) % MOD
                w = (w * wlen) % MOD
        length <<= 1
    if invert:
        inv_n = pow(n, MOD - 2, MOD)
        for i in range(n):
            a[i] = (a[i] * inv_n) % MOD


def ntt_mul(a, b):
    if not a or not b:
        return []
    need = len(a) + len(b) - 1
    n = 1
    while n < need:
        n <<= 1
    fa = a + [0] * (n - len(a))
    fb = b + [0] * (n - len(b))
    ntt(fa, False)
    ntt(fb, False)
    for i in range(n):
        fa[i] = (fa[i] * fb[i]) % MOD
    ntt(fa, True)
    return fa[:need]


def fft(a, invert):
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        ang = 2 * math.pi / length * (-1 if invert else 1)
        wlen = complex(math.cos(ang), math.sin(ang))
        half = length >> 1
        for i in range(0, n, length):
            w = 1 + 0j
            for k in range(half):
                u = a[i + k]
                v = a[i + k + half] * w
                a[i + k] = u + v
                a[i + k + half] = u - v
                w *= wlen
        length <<= 1
    if invert:
        for i in range(n):
            a[i] /= n


def fft_mul_mod(a, b, mod=MOD):
    if not a or not b:
        return []
    need = len(a) + len(b) - 1
    n = 1
    while n < need:
        n <<= 1
    fa = [complex(x, 0) for x in a] + [0j] * (n - len(a))
    fb = [complex(x, 0) for x in b] + [0j] * (n - len(b))
    fft(fa, False)
    fft(fb, False)
    for i in range(n):
        fa[i] *= fb[i]
    fft(fa, True)
    return [int(round(fa[i].real)) % mod for i in range(need)]


def main():
    # Edge-case guard checks
    assert schoolbook_mul([], [1, 2]) == []
    assert ntt_mul([], [1, 2]) == []
    assert fft_mul_mod([], [1, 2]) == []

    # Warmup to stabilize CPython allocator & bytecode caches
    w_a = [i % 100 for i in range(64)]
    w_b = [(i * 3) % 100 for i in range(64)]
    _ = schoolbook_mul(w_a, w_b), ntt_mul(w_a, w_b), fft_mul_mod(w_a, w_b)

    r1_ntt, r1_sb, r1_fft = [], [], []
    r2_ntt, r2_sb, r2_fft = [], [], []
    r3_ntt_err, r3_fft_err = [], []

    for s in SEEDS:
        rng = random.Random(s)
        # R1 (n=16, 30x repeat)
        a1 = [rng.randint(0, 1000) for _ in range(16)]
        b1 = [rng.randint(0, 1000) for _ in range(16)]
        t0 = time.perf_counter()
        for _ in range(30): ref1 = schoolbook_mul(a1, b1)
        r1_sb.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        for _ in range(30): out1 = ntt_mul(a1, b1)
        r1_ntt.append((time.perf_counter() - t0) * 1000)
        assert out1 == ref1
        t0 = time.perf_counter()
        for _ in range(30): f1 = fft_mul_mod(a1, b1)
        r1_fft.append((time.perf_counter() - t0) * 1000)
        assert f1 == ref1

        # R2 (n=256, 5x repeat averaged to reduce OS jitter)
        a2 = [rng.randint(0, 1000) for _ in range(256)]
        b2 = [rng.randint(0, 1000) for _ in range(256)]
        t0 = time.perf_counter()
        for _ in range(5): ref2 = schoolbook_mul(a2, b2)
        r2_sb.append((time.perf_counter() - t0) * 1000 / 5.0)
        t0 = time.perf_counter()
        for _ in range(5): out2 = ntt_mul(a2, b2)
        r2_ntt.append((time.perf_counter() - t0) * 1000 / 5.0)
        t0 = time.perf_counter()
        for _ in range(5): f2 = fft_mul_mod(a2, b2)
        r2_fft.append((time.perf_counter() - t0) * 1000 / 5.0)
        assert out2 == ref2 and f2 == ref2

        # R3 (n=128, large coeffs ~ 10^8 -> product ~ 10^18 > float64 2^53)
        a3 = [rng.randint(10**7, 10**8) for _ in range(128)]
        b3 = [rng.randint(10**7, 10**8) for _ in range(128)]
        ref3 = schoolbook_mul(a3, b3)
        out3 = ntt_mul(a3, b3)
        f3 = fft_mul_mod(a3, b3)
        r3_ntt_err.append(sum(1 for x, y in zip(out3, ref3) if x != y) / len(ref3) * 100.0)
        r3_fft_err.append(sum(1 for x, y in zip(f3, ref3) if x != y) / len(ref3) * 100.0)

    t_r1_sb_wins = paired_t(r1_ntt, r1_sb)
    t_r2_ntt_wins = paired_t(r2_sb, r2_ntt)
    t_r3_fft_err = paired_t(r3_fft_err, r3_ntt_err)

    verdict = "有条件成立" if (t_r1_sb_wins[2] > T_CRIT and t_r2_ntt_wins[2] > T_CRIT and t_r3_fft_err[2] > T_CRIT) else "部分成立"
    results = {
        "seeds": SEEDS,
        "regime1_small_n16_ms": {
            "ntt": {"mean": round(statistics.mean(r1_ntt), 3), "std": round(statistics.stdev(r1_ntt), 3)},
            "schoolbook": {"mean": round(statistics.mean(r1_sb), 3), "std": round(statistics.stdev(r1_sb), 3)},
            "fft": {"mean": round(statistics.mean(r1_fft), 3), "std": round(statistics.stdev(r1_fft), 3)},
        },
        "regime2_large_n256_ms": {
            "ntt": {"mean": round(statistics.mean(r2_ntt), 3), "std": round(statistics.stdev(r2_ntt), 3)},
            "schoolbook": {"mean": round(statistics.mean(r2_sb), 3), "std": round(statistics.stdev(r2_sb), 3)},
            "fft": {"mean": round(statistics.mean(r2_fft), 3), "std": round(statistics.stdev(r2_fft), 3)},
        },
        "regime3_large_coeff_error_pct": {
            "ntt": {"mean": round(statistics.mean(r3_ntt_err), 3), "std": round(statistics.stdev(r3_ntt_err), 3)},
            "fft": {"mean": round(statistics.mean(r3_fft_err), 3), "std": round(statistics.stdev(r3_fft_err), 3)},
        },
        "tests": {
            "r1_ntt_slower_than_sb_t": round(t_r1_sb_wins[2], 3),
            "r2_ntt_faster_than_sb_t": round(t_r2_ntt_wins[2], 3),
            "r3_fft_error_gt_ntt_t": round(t_r3_fft_err[2], 3),
            "t_crit_df11": T_CRIT
        },
        "verdict": verdict
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    cols = ["#2563eb", "#ef4444", "#f59e0b"]
    axes[0].bar(["NTT", "Schoolbook", "Float64 FFT"], [results["regime1_small_n16_ms"][k]["mean"] for k in ("ntt","schoolbook","fft")],
                yerr=[results["regime1_small_n16_ms"][k]["std"] for k in ("ntt","schoolbook","fft")], capsize=4, color=cols)
    axes[0].set_title("Regime 1: Small n=16 (30x) Runtime")
    axes[0].set_ylabel("Time (ms)")
    axes[1].bar(["NTT", "Schoolbook", "Float64 FFT"], [results["regime2_large_n256_ms"][k]["mean"] for k in ("ntt","schoolbook","fft")],
                yerr=[results["regime2_large_n256_ms"][k]["std"] for k in ("ntt","schoolbook","fft")], capsize=4, color=cols)
    axes[1].set_title("Regime 2: Large n=256 Avg Runtime (5x)")
    axes[1].set_ylabel("Time (ms)")
    axes[2].bar(["NTT (Exact)", "Float64 FFT"], [results["regime3_large_coeff_error_pct"]["ntt"]["mean"], results["regime3_large_coeff_error_pct"]["fft"]["mean"]],
                yerr=[results["regime3_large_coeff_error_pct"]["ntt"]["std"], results["regime3_large_coeff_error_pct"]["fft"]["std"]], capsize=4, color=["#2563eb", "#f59e0b"])
    axes[2].set_title("Regime 3: Large Coeffs (1e8) Error Rate")
    axes[2].set_ylabel("Mismatch Rate (%)")
    fig.suptitle(f"NTT mod 998244353 vs Schoolbook & Float64 FFT (12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    print("P12 DONE (V3):", json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
