#!/usr/bin/env python3
"""P13 Exploratory Lab: Secant vs Newton-Raphson / Brent / Bisection Root-Finding (12 seeds)."""
import json, math, random, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT = 2.201  # df=11, two-tailed alpha=0.05
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

TOL = 1e-11
MAX_IT = 120

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    t_val = mean_d / (sd_d / math.sqrt(n)) if sd_d > 1e-12 else (999.0 if mean_d > 1e-12 else -999.0 if mean_d < -1e-12 else 0.0)
    return mean_d, sd_d, t_val

def solve_bisection(f, a, b):
    fa, fb = f(a), f(b)
    evals = 2
    for _ in range(MAX_IT):
        m = 0.5 * (a + b)
        fm = f(m); evals += 1
        if abs(fm) < TOL or 0.5 * (b - a) < TOL:
            return m, evals, True
        if fa * fm <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return 0.5 * (a + b), evals, False

def solve_brent(f, a, b):
    fa, fb = f(a), f(b)
    evals = 2
    if abs(fa) < abs(fb):
        a, b = b, a; fa, fb = fb, fa
    c, fc = a, fa
    d = b - a
    mflag = True
    for _ in range(MAX_IT):
        if abs(fb) < TOL or abs(b - a) < TOL:
            return b, evals, True
        if fa != fb and fa != fc and fb != fc:
            s = (a*fb*fc)/((fa-fb)*(fa-fc)) + (b*fa*fc)/((fb-fa)*(fb-fc)) + (c*fa*fb)/((fc-fa)*(fc-fb))
        elif fb != fa:
            s = b - fb * (b - a) / (fb - fa)
        else:
            s = 0.5 * (a + b)
        cond1 = not ((3*a + b)/4 <= s <= b or b <= s <= (3*a + b)/4)
        cond2 = mflag and abs(s - b) >= 0.5 * abs(b - c)
        cond3 = (not mflag) and abs(s - b) >= 0.5 * abs(c - d)
        cond4 = mflag and abs(b - c) < TOL
        cond5 = (not mflag) and abs(c - d) < TOL
        if cond1 or cond2 or cond3 or cond4 or cond5:
            s = 0.5 * (a + b)
            mflag = True
        else:
            mflag = False
        fs = f(s); evals += 1
        d, c, fc = c, b, fb
        if fa * fs < 0:
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a; fa, fb = fb, fa
    return b, evals, False

def solve_newton(f, df, x0):
    x = x0
    evals = 0
    for _ in range(MAX_IT):
        fx = f(x); evals += 1
        if abs(fx) < TOL:
            return x, evals, True
        dfx = df(x); evals += 1
        if abs(dfx) < 1e-14:
            return x, evals, False
        xn = x - fx / dfx
        if not math.isfinite(xn) or abs(xn) > 1e6:
            return xn, evals, False
        if abs(xn - x) < TOL:
            return xn, evals, True
        x = xn
    return x, evals, False

def solve_secant(f, x0, x1):
    f0, f1 = f(x0), f(x1)
    evals = 2
    for _ in range(MAX_IT):
        if abs(f1) < TOL:
            return x1, evals, True
        denom = f1 - f0
        if abs(denom) < 1e-15:
            return x1, evals, False
        x2 = x1 - f1 * (x1 - x0) / denom
        if not math.isfinite(x2) or abs(x2) > 1e6:
            return x2, evals, False
        f2 = f(x2); evals += 1
        if abs(f2) < TOL or abs(x2 - x1) < TOL:
            return x2, evals, True
        x0, f0, x1, f1 = x1, f1, x2, f2
    return x1, evals, False

def main():
    seeds = list(range(301, 313))
    evals = {m: [] for m in ("Secant", "Newton", "Brent", "Bisection")}
    conv = {m: 0 for m in ("Secant", "Newton", "Brent", "Bisection")}
    total_probs = 0
    for s in seeds:
        rng = random.Random(s)
        seed_e = {m: [] for m in evals}
        for _ in range(15):
            total_probs += 1
            r = rng.uniform(0.6, 2.2)
            c = rng.uniform(0.4, 1.8)
            k = rng.uniform(0.3, 1.1)
            f = lambda x, r=r, c=c, k=k: (x - r) * (math.exp(k * (x - r)) + c) + 0.15 * math.sin(x - r)
            df = lambda x, r=r, c=c, k=k: (math.exp(k * (x - r)) + c) + (x - r) * k * math.exp(k * (x - r)) + 0.15 * math.cos(x - r)
            a, b = r - rng.uniform(0.5, 1.2), r + rng.uniform(0.5, 1.2)
            for name, res in [
                ("Secant", solve_secant(f, a, b)),
                ("Newton", solve_newton(f, df, 0.5*(a+b))),
                ("Brent", solve_brent(f, a, b)),
                ("Bisection", solve_bisection(f, a, b)),
            ]:
                x_hat, ev, ok = res
                if ok and abs(x_hat - r) < 1e-7:
                    conv[name] += 1
                seed_e[name].append(ev)
        for m in evals:
            evals[m].append(statistics.mean(seed_e[m]))

    summary = {m: {"mean_evals": round(statistics.mean(evals[m]), 3), "sd": round(statistics.stdev(evals[m]), 3),
                   "conv_rate": round(conv[m] / total_probs, 4)} for m in evals}
    paired = {}
    for base in ("Newton", "Brent", "Bisection"):
        md, sd, tv = paired_t(evals["Secant"], evals[base])
        paired[base] = {"mean_diff": round(md, 3), "sd": round(sd, 3), "t_stat": round(tv, 3), "fewer_sig": (md < 0 and abs(tv) > T_CRIT)}

    beats_brent_bisect = paired["Brent"]["fewer_sig"] and paired["Bisection"]["fewer_sig"]
    beats_newton = paired["Newton"]["fewer_sig"]
    low_fail = summary["Secant"]["conv_rate"] >= 0.90
    if beats_brent_bisect and beats_newton and low_fail:
        verdict = "成立"
    elif beats_brent_bisect and low_fail:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    with open("results.json", "w", encoding="utf-8") as fh:
        json.dump({"seeds": seeds, "total_problems": total_probs, "t_crit": T_CRIT, "verdict": verdict, "summary": summary, "paired_vs_Secant": paired}, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5), dpi=140)
    names = ["Secant", "Newton", "Brent", "Bisection"]
    colors = ["#2563eb", "#10b981", "#f97316", "#64748b"]
    means = [summary[m]["mean_evals"] for m in names]
    sds = [summary[m]["sd"] for m in names]
    e_ymax = max(m + s for m, s in zip(means, sds)) * 1.20
    b1 = axes[0].bar(names, means, yerr=sds, capsize=4, color=colors, alpha=0.9)
    axes[0].set_title("Mean Scalar Function/Derivative Evals (±1 SD)", fontsize=9.8, fontweight="bold")
    axes[0].set_ylabel("Total Evaluations (lower is better)")
    axes[0].set_ylim(0, e_ymax)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    for b, v, s in zip(b1, means, sds):
        axes[0].text(b.get_x()+b.get_width()/2, v + s + e_ymax*0.03, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5)

    rates = [summary[m]["conv_rate"] * 100 for m in names]
    b2 = axes[1].bar(names, rates, color=colors, alpha=0.9)
    axes[1].set_title("Convergence Rate Across 180 Seeded Problems (%)", fontsize=9.8, fontweight="bold")
    axes[1].set_ylabel("Convergence (%)")
    axes[1].set_ylim(0, 114)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    for b, v in zip(b2, rates):
        axes[1].text(b.get_x()+b.get_width()/2, v + 2.2, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5)

    fig.suptitle(f"P13: Secant vs Newton / Brent / Bisection (12 Seeds, 180 Problems) — Verdict: {VERDICT_EN[verdict]}", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig("benchmark_plot.png", dpi=140)
    print(f"P13 DONE verdict={verdict} Secant={summary['Secant']['mean_evals']}({summary['Secant']['conv_rate']}) Newton={summary['Newton']['mean_evals']} Brent={summary['Brent']['mean_evals']} Bisect={summary['Bisection']['mean_evals']}")

if __name__ == "__main__":
    main()
