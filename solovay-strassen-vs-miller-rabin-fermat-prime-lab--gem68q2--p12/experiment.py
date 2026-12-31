#!/usr/bin/env python3
"""12-seed reproducible benchmark: Solovay-Strassen vs Miller-Rabin vs Fermat vs Trial+Fermat."""
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(100, 112))
K_ROUNDS = 5
T_CRIT_DF11 = 2.201

# Known Carmichael numbers (verified composite, Fermat liars for every coprime base)
CARMICHAEL_NUMS = [
    561, 1105, 1729, 2465, 2821, 6601, 8911, 10585, 15841, 29341,
    41041, 46657, 52633, 62745, 63973, 75361, 101101, 115921, 126217, 162401,
    172081, 188461, 252601, 278545, 294409, 314821, 334153, 340561, 399001, 410041,
    449065, 488881, 512461, 530881, 552721, 656601, 658801, 670033, 748657, 825265,
]


def paired_ttest(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 6),
        "std_diff": round(math.sqrt(max(var_d, 0.0)), 6),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant_005": abs(t_stat) > T_CRIT_DF11,
    }


def is_prime_exact(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def jacobi(a, n):
    a %= n
    res = 1
    while a != 0:
        while (a & 1) == 0:
            a >>= 1
            if (n & 7) in (3, 5):
                res = -res
        a, n = n, a
        if (a & 3) == 3 and (n & 3) == 3:
            res = -res
        a %= n
    return res if n == 1 else 0


def fermat_test(n, bases):
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False
    for a in bases:
        if pow(a, n - 1, n) != 1:
            return False
    return True


def trial_fermat_test(n, bases):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97):
        if n == p:
            return True
        if n % p == 0:
            return False
    return fermat_test(n, bases)


def solovay_strassen(n, bases):
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False
    for a in bases:
        j = jacobi(a, n)
        if j == 0:
            return False
        if pow(a, (n - 1) // 2, n) != (j % n):
            return False
    return True


def miller_rabin(n, bases):
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False
    d = n - 1
    r = 0
    while (d & 1) == 0:
        d >>= 1
        r += 1
    for a in bases:
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def main():
    # Sanity check: all Carmichael numbers are truly composite
    for c in CARMICHAEL_NUMS:
        assert not is_prime_exact(c), f"{c} is prime!"

    algos = {
        "Solovay-Strassen": solovay_strassen,
        "Miller-Rabin": miller_rabin,
        "Fermat": fermat_test,
        "Trial97+Fermat": trial_fermat_test,
    }
    fpr_by_algo = {k: [] for k in algos}
    ms_by_algo = {k: [] for k in algos}

    for seed in SEEDS:
        rng = random.Random(seed * 97 + 13)
        # 40 Carmichael numbers + 160 random odd composites in [1001, 999999]
        composites = list(CARMICHAEL_NUMS)
        while len(composites) < 200:
            x = rng.randrange(1001, 999999, 2)
            if not is_prime_exact(x):
                composites.append(x)

        # Shared per-composite random bases so paired comparison is exact
        base_lists = [[rng.randrange(2, n - 1) for _ in range(K_ROUNDS)] for n in composites]

        for name, fn in algos.items():
            t0 = time.perf_counter()
            fp = 0
            for n, bases in zip(composites, base_lists):
                if fn(n, bases):
                    fp += 1
            dt_ms = (time.perf_counter() - t0) * 1000.0
            fpr_by_algo[name].append(fp / len(composites))
            ms_by_algo[name].append(dt_ms)

    summary = {}
    for name in algos:
        fs = fpr_by_algo[name]
        ms = ms_by_algo[name]
        mf = sum(fs) / len(fs)
        sf = math.sqrt(sum((x - mf) ** 2 for x in fs) / (len(fs) - 1))
        mm = sum(ms) / len(ms)
        sm = math.sqrt(sum((x - mm) ** 2 for x in ms) / (len(ms) - 1))
        summary[name] = {
            "mean_fpr": round(mf, 5),
            "std_fpr": round(sf, 5),
            "mean_ms": round(mm, 3),
            "std_ms": round(sm, 3),
        }

    t_ss_vs_fermat = paired_ttest(fpr_by_algo["Solovay-Strassen"], fpr_by_algo["Fermat"])
    t_ss_vs_mr_fpr = paired_ttest(fpr_by_algo["Solovay-Strassen"], fpr_by_algo["Miller-Rabin"])
    t_ss_vs_mr_ms = paired_ttest(ms_by_algo["Solovay-Strassen"], ms_by_algo["Miller-Rabin"])
    fpr_gap_mr = abs(summary["Solovay-Strassen"]["mean_fpr"] - summary["Miller-Rabin"]["mean_fpr"])
    time_ratio_mr = summary["Solovay-Strassen"]["mean_ms"] / max(summary["Miller-Rabin"]["mean_ms"], 1e-9)

    cond1 = t_ss_vs_fermat["significant_005"] and t_ss_vs_fermat["mean_diff"] < 0
    cond2 = fpr_gap_mr <= 0.005 and time_ratio_mr <= 1.20
    if cond1 and cond2:
        verdict = "成立"
    elif cond1:
        verdict = "有条件成立" if fpr_gap_mr <= 0.005 else "部分成立"
    else:
        verdict = "已否证"

    res = {
        "experiment": "Solovay-Strassen vs Miller-Rabin vs Fermat vs Trial97+Fermat (200 adversarial composites, k=5, 12 seeds)",
        "seeds": SEEDS,
        "summary": summary,
        "metrics": {
            "ss_vs_mr_fpr_gap": round(fpr_gap_mr, 5),
            "ss_vs_mr_time_ratio": round(time_ratio_mr, 3),
        },
        "paired_tests": {
            "ss_vs_fermat_fpr": t_ss_vs_fermat,
            "ss_vs_mr_fpr": t_ss_vs_mr_fpr,
            "ss_vs_mr_ms": t_ss_vs_mr_ms,
        },
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    names = list(algos.keys())
    colors = ["#2563eb", "#10b981", "#ef4444", "#f59e0b"]

    fprs = [summary[k]["mean_fpr"] * 100 for k in names]
    fpr_errs = [summary[k]["std_fpr"] * 100 for k in names]
    b1 = axes[0].bar(names, fprs, yerr=fpr_errs, capsize=4, color=colors, edgecolor="#1e293b", linewidth=0.8)
    axes[0].set_title("False Positive Rate on Adversarial Composites (%)", fontsize=10.5, fontweight="bold", pad=10)
    axes[0].set_ylabel("FPR % (lower is better)", fontsize=9.5)
    top0 = max(v + e for v, e in zip(fprs, fpr_errs))
    axes[0].set_ylim(0, top0 * 1.22 + 0.8)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    axes[0].tick_params(axis="x", labelsize=8.5)
    for b, v, e in zip(b1, fprs, fpr_errs):
        axes[0].text(b.get_x() + b.get_width()/2, v + e + top0*0.03 + 0.15, f"{v:.2f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    tms = [summary[k]["mean_ms"] for k in names]
    t_errs = [summary[k]["std_ms"] for k in names]
    b2 = axes[1].bar(names, tms, yerr=t_errs, capsize=4, color=colors, edgecolor="#1e293b", linewidth=0.8)
    axes[1].set_title("Total Runtime per 200 Composites (k=5, ms)", fontsize=10.5, fontweight="bold", pad=10)
    axes[1].set_ylabel("Runtime (ms, mean ± SD)", fontsize=9.5)
    top1 = max(v + e for v, e in zip(tms, t_errs))
    axes[1].set_ylim(0, top1 * 1.22)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    axes[1].tick_params(axis="x", labelsize=8.5)
    for b, v, e in zip(b2, tms, t_errs):
        axes[1].text(b.get_x() + b.get_width()/2, v + e + top1*0.03, f"{v:.2f}ms", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle(f"Primality Tests on Carmichael+Composite Suite (12 Seeds) | SS/MR Time={time_ratio_mr:.2f}x", fontsize=11.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P12 DONE: verdict={verdict} SS_FPR={summary['Solovay-Strassen']['mean_fpr']:.4f} MR_FPR={summary['Miller-Rabin']['mean_fpr']:.4f} Fermat_FPR={summary['Fermat']['mean_fpr']:.4f} time_ratio={time_ratio_mr:.2f}x")


if __name__ == "__main__":
    main()
