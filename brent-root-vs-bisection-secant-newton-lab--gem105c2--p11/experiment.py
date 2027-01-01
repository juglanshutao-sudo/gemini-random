import json
import math
import os
import random
import statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10501, 10513))
T_CRIT_DF11 = 2.201


def paired_t_test(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd = statistics.stdev(diffs) if n > 1 else 0.0
    if sd == 0.0:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0, "deterministic": True, "significant": abs(mean_d) > 0}
    t_stat = mean_d / (sd / math.sqrt(n))
    return {"mean_diff": mean_d, "sd_diff": sd, "t_stat": t_stat, "deterministic": False, "significant": abs(t_stat) > T_CRIT_DF11}


def bisection(f, a, b, tol=1e-12, max_iter=120):
    fa, fb = f(a), f(b)
    evals = 2
    if fa * fb > 0:
        return a, evals, False
    for _ in range(max_iter):
        m = 0.5 * (a + b)
        fm = f(m); evals += 1
        if abs(fm) < tol or 0.5 * (b - a) < tol:
            return m, evals, True
        if (fa < 0 and fm < 0) or (fa > 0 and fm > 0):
            a, fa = m, fm
        else:
            b, fb = m, fm
    return 0.5 * (a + b), evals, False


def secant(f, a, b, tol=1e-12, max_iter=120):
    x0, x1 = a, b
    f0, f1 = f(x0), f(x1)
    evals = 2
    for _ in range(max_iter):
        if abs(f1 - f0) < 1e-18:
            return x1, evals, False
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        if not math.isfinite(x2) or abs(x2) > 1e6:
            return x1, evals, False
        try:
            f2 = f(x2); evals += 1
        except OverflowError:
            return x1, evals, False
        if abs(f2) < tol or abs(x2 - x1) < tol:
            return x2, evals, (a - 1e-9 <= x2 <= b + 1e-9)
        x0, f0, x1, f1 = x1, f1, x2, f2
    return x1, evals, False


def newton(f, df, a, b, tol=1e-12, max_iter=120):
    x = 0.5 * (a + b)
    evals = 0
    for _ in range(max_iter):
        try:
            fx = f(x); dfx = df(x); evals += 2
        except OverflowError:
            return x, evals, False
        if abs(fx) < tol:
            return x, evals, (a - 1e-9 <= x <= b + 1e-9)
        if abs(dfx) < 1e-15:
            return x, evals, False
        xn = x - fx / dfx
        if not math.isfinite(xn) or abs(xn) > 1e6:
            return x, evals, False
        if abs(xn - x) < tol:
            return xn, evals, (a - 1e-9 <= xn <= b + 1e-9)
        x = xn
    return x, evals, False


def brent(f, a, b, tol=1e-12, max_iter=120):
    fa, fb = f(a), f(b)
    evals = 2
    if fa * fb > 0:
        return b, evals, False
    if abs(fa) < abs(fb):
        a, b = b, a; fa, fb = fb, fa
    c, fc = a, fa
    mflag = True
    d = 0.0
    for _ in range(max_iter):
        if abs(fb) < tol or abs(b - a) < tol:
            return b, evals, True
        if fa != fc and fb != fc:
            s = (a * fb * fc / ((fa - fb) * (fa - fc))
                 + b * fa * fc / ((fb - fa) * (fb - fc))
                 + c * fa * fb / ((fc - fa) * (fc - fb)))
        else:
            s = b - fb * (b - a) / (fb - fa)
        cond1 = not ((3 * a + b) / 4 <= s <= b or b <= s <= (3 * a + b) / 4)
        cond2 = mflag and abs(s - b) >= abs(b - c) / 2
        cond3 = (not mflag) and abs(s - b) >= abs(c - d) / 2
        cond4 = mflag and abs(b - c) < tol
        cond5 = (not mflag) and abs(c - d) < tol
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


def build_suite(seed):
    rng = random.Random(seed)
    probs = []
    for _ in range(10):
        r1 = rng.uniform(0.3, 1.7)
        probs.append((lambda x, r=r1: math.exp(x - r) - 1.0 + 0.2 * math.sin(x - r),
                      lambda x, r=r1: math.exp(x - r) + 0.2 * math.cos(x - r), -0.5, 2.5, r1))
        r2 = rng.uniform(-0.4, 0.4)
        k2 = rng.uniform(6.0, 10.0)
        probs.append((lambda x, r=r2, k=k2: math.tanh(k * (x - r)),
                      lambda x, r=r2, k=k2: k / (math.cosh(k * (x - r)) ** 2), -2.5, 3.0, r2))
        r3 = rng.uniform(0.2, 0.9)
        probs.append((lambda x, r=r3: (x - r) ** 3 + 0.01 * (x - r),
                      lambda x, r=r3: 3 * (x - r) ** 2 + 0.01, -1.5, 2.5, r3))
    return probs


def run():
    methods = ["brent", "bisection", "secant", "newton"]
    per_seed = []
    all_conv_evals = {m: [] for m in methods}
    failed_counts = {m: 0 for m in methods}
    total_tasks = 0

    for seed in SEEDS:
        probs = build_suite(seed)
        total_tasks += len(probs)
        stats = {m: {"evals": [], "conv_evals": [], "ok": 0} for m in methods}
        for f, df, a, b, true_r in probs:
            for name, res in [
                ("brent", brent(f, a, b)),
                ("bisection", bisection(f, a, b)),
                ("secant", secant(f, a, b)),
                ("newton", newton(f, df, a, b)),
            ]:
                x, ev, ok = res
                converged = ok and abs(x - true_r) < 1e-7
                stats[name]["evals"].append(ev)
                if converged:
                    stats[name]["ok"] += 1
                    stats[name]["conv_evals"].append(ev)
                    all_conv_evals[name].append(ev)
                else:
                    failed_counts[name] += 1
        n_p = len(probs)
        per_seed.append({
            "seed": seed,
            **{f"{m}_evals": round(statistics.mean(stats[m]["evals"]), 4) for m in methods},
            **{f"{m}_evals_converged": round(statistics.mean(stats[m]["conv_evals"]), 4) for m in methods},
            **{f"{m}_conv": round(stats[m]["ok"] / n_p, 4) for m in methods},
        })

    brent_e = [r["brent_evals"] for r in per_seed]
    bisec_e = [r["bisection_evals"] for r in per_seed]
    brent_c = statistics.mean(r["brent_conv"] for r in per_seed)
    bisec_c = statistics.mean(r["bisection_conv"] for r in per_seed)
    sec_c = statistics.mean(r["secant_conv"] for r in per_seed)
    newt_c = statistics.mean(r["newton_conv"] for r in per_seed)

    reduction_vs_bisec = 1.0 - statistics.mean(brent_e) / statistics.mean(bisec_e)
    t_vs_bisec = paired_t_test(bisec_e, brent_e)
    verdict = "成立" if (brent_c == 1.0 and reduction_vs_bisec >= 0.45 and t_vs_bisec["significant"] and brent_c > sec_c and brent_c > newt_c) else "部分成立"

    mean_evals_all = {m: round(statistics.mean([r[f"{m}_evals"] for r in per_seed]), 2) for m in methods}
    mean_evals_conv = {m: round(statistics.mean(all_conv_evals[m]), 2) for m in methods}

    summary = {
        "seeds": len(SEEDS),
        "total_tasks": total_tasks,
        "verdict": verdict,
        "cost_accounting_note": "Newton charges 2 evaluations per step (f + df). Unconverged early-aborted runs are separated from converged-only means to prevent early-abort bias.",
        "mean_evals_converged": mean_evals_conv,
        "mean_evals_all_runs": mean_evals_all,
        "failed_runs_out_of_360": failed_counts,
        "convergence_rate": {
            "brent": round(brent_c, 4),
            "bisection": round(bisec_c, 4),
            "secant": round(sec_c, 4),
            "newton": round(newt_c, 4),
        },
        "brent_eval_reduction_vs_bisection": round(reduction_vs_bisec, 4),
        "paired_t_bisection_minus_brent": t_vs_bisec,
        "per_seed": per_seed,
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.5), dpi=140)
    labels = ["Brent", "Bisection", "Secant", "Newton"]
    means = [mean_evals_conv[m.lower()] for m in labels]
    stds = [statistics.stdev([r[f"{m.lower()}_evals_converged"] for r in per_seed]) for m in labels]
    colors = ["#2563eb", "#64748b", "#f59e0b", "#ef4444"]
    bars1 = ax1.bar(labels, means, yerr=stds, capsize=4, color=colors, edgecolor="#1e293b")
    ax1.set_ylim(0, max(means) * 1.2)
    ax1.set_title("Converged-Only Mean Evals (No Early-Abort Bias)")
    ax1.set_ylabel("Function Evaluations (lower is faster)")
    for b, m, lbl in zip(bars1, means, labels):
        fail_n = failed_counts[lbl.lower()]
        note = f"{m:.2f}" if fail_n == 0 else f"{m:.2f}\n({fail_n} fail)"
        ax1.text(b.get_x() + b.get_width() / 2, m + 1.4, note, ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.grid(axis="y", alpha=0.3)

    convs = [summary["convergence_rate"][m.lower()] * 100 for m in labels]
    ax2.bar(labels, convs, color=colors, edgecolor="#1e293b")
    ax2.set_ylim(0, 115)
    ax2.set_title("In-Bracket Convergence Rate (360 Tasks)")
    ax2.set_ylabel("Convergence Rate (%)")
    for i, v in enumerate(convs):
        ax2.text(i, v + 2.5, f"{v:.1f}%", ha="center", fontsize=9, fontweight="bold")
    ax2.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close()
    print(f"P11 Brent Root Lab DONE | verdict={verdict} | conv_evals={mean_evals_conv} | conv={summary['convergence_rate']} | t={t_vs_bisec['t_stat']:.2f}")


if __name__ == "__main__":
    run()
