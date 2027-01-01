#!/usr/bin/env python3
"""P15 Exploratory R&D Lab: Brent's 1D Parabolic-Interpolation Minimization vs Golden-Section, Fibonacci & Ternary Search.

Hypothesis: Brent's 1D derivative-free minimizer (parabolic interpolation + golden-section fallback)
converges to tolerance 1e-6 with >=40% fewer function evaluations than Golden-Section Search,
Fibonacci Search, and Ternary Search across Smooth Unimodal, Non-Smooth V-Shaped |x - x*|, and
Flat-Valley Quartic (x - x*)^4 functions (12 randomized optimum locations x* in [0.18, 0.82], df=11, t_crit=2.201).
Failure criterion: On Non-Smooth V-Shaped |x - x*| (where quadratic approximation fails at the kink)
and Flat-Valley Quartic (x - x*)^4 (where f''(x*) = 0 causes slow/degenerate parabolic steps), Brent's
method falls back to golden-section steps or slows down and loses its >=40% evaluation reduction, yielding
an honest verdict '有条件成立'.
"""
import json, math, random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(401, 413))  # 12 seeds
TOL = 1e-6
T_CRIT = 2.201


def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / (n - 1)
    if var <= 0.0:
        return 0.0 if mean == 0.0 else (1e6 if mean > 0 else -1e6)
    return mean / math.sqrt(var / n)


def golden_section(f, a, b, tol=TOL):
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c = b - phi * (b - a)
    d = a + phi * (b - a)
    fc, fd = f(c), f(d)
    evals = 2
    while (b - a) > 2.0 * tol:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - phi * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + phi * (b - a)
            fd = f(d)
        evals += 1
    return 0.5 * (a + b), evals


def fibonacci_search(f, a, b, tol=TOL):
    # Precompute Fibonacci numbers until F_n >= (b - a) / (2 * tol)
    fib = [1, 1]
    target = (b - a) / (2.0 * tol)
    while fib[-1] < target:
        fib.append(fib[-1] + fib[-2])
    n = len(fib) - 1
    c = a + (fib[n - 2] / fib[n]) * (b - a)
    d = a + (fib[n - 1] / fib[n]) * (b - a)
    fc, fd = f(c), f(d)
    evals = 2
    for k in range(1, n - 1):
        if fc < fd:
            b, d, fd = d, c, fc
            c = a + (fib[n - k - 2] / fib[n - k]) * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + (fib[n - k - 1] / fib[n - k]) * (b - a)
            fd = f(d)
        evals += 1
    return 0.5 * (a + b), evals


def ternary_search(f, a, b, tol=TOL):
    evals = 0
    while (b - a) > 2.0 * tol:
        m1 = a + (b - a) / 3.0
        m2 = b - (b - a) / 3.0
        f1, f2 = f(m1), f(m2)
        evals += 2
        if f1 < f2:
            b = m2
        else:
            a = m1
    return 0.5 * (a + b), evals


def brent_minimize(f, a, b, tol=TOL, max_iter=200):
    CGOLD = 0.3819660112501051
    ZEPS = 1e-10
    x = w = v = a + CGOLD * (b - a)
    fx = fw = fv = f(x)
    evals = 1
    d = e = 0.0
    for _ in range(max_iter):
        xm = 0.5 * (a + b)
        tol1 = tol * abs(x) + ZEPS
        tol2 = 2.0 * tol1
        if abs(x - xm) <= (tol2 - 0.5 * (b - a)):
            return x, evals
        use_golden = True
        if abs(e) > tol1:
            r = (x - w) * (fx - fv)
            q = (x - v) * (fx - fw)
            p = (x - v) * q - (x - w) * r
            q = 2.0 * (q - r)
            if q > 0.0:
                p = -p
            q = abs(q)
            etemp = e
            e = d
            if abs(p) < abs(0.5 * q * etemp) and p > q * (a - x) and p < q * (b - x):
                d = p / q
                u = x + d
                if (u - a) < tol2 or (b - u) < tol2:
                    d = tol1 if xm >= x else -tol1
                use_golden = False
        if use_golden:
            e = (a - x) if x >= xm else (b - x)
            d = CGOLD * e
        u = x + d if abs(d) >= tol1 else x + (tol1 if d > 0 else -tol1)
        fu = f(u)
        evals += 1
        if fu <= fx:
            if u >= x:
                a = x
            else:
                b = x
            v, fv = w, fw
            w, fw = x, fx
            x, fx = u, fu
        else:
            if u < x:
                a = u
            else:
                b = u
            if fu <= fw or w == x:
                v, fv = w, fw
                w, fw = u, fu
            elif fu <= fv or v == x or v == w:
                v, fv = u, fu
    return x, evals


def make_objective(regime, xstar):
    if regime == "smooth_unimodal":
        return lambda x: (x - xstar) ** 2 + 0.35 * math.exp(0.8 * (x - xstar)) - 0.28 * (x - xstar)
    elif regime == "nonsmooth_v":
        return lambda x: abs(x - xstar) + 0.15 * (x - xstar) ** 2
    elif regime == "flat_quartic":
        return lambda x: (x - xstar) ** 4
    raise ValueError(regime)


def main():
    out_dir = Path(__file__).resolve().parent
    regimes = ["smooth_unimodal", "nonsmooth_v", "flat_quartic"]
    summary = {}
    for reg in regimes:
        b_ev, g_ev, f_ev, t_ev = [], [], [], []
        b_err, g_err, f_err = [], [], []
        for s in SEEDS:
            rng = random.Random(s)
            xstar = rng.uniform(0.18, 0.82)
            f = make_objective(reg, xstar)
            xb, eb = brent_minimize(f, 0.0, 1.0, TOL)
            xg, eg = golden_section(f, 0.0, 1.0, TOL)
            xf, ef = fibonacci_search(f, 0.0, 1.0, TOL)
            xt, et = ternary_search(f, 0.0, 1.0, TOL)
            assert abs(f(xb) - f(xstar)) < 2e-6 and abs(f(xg) - f(xstar)) < 2e-6 and abs(f(xf) - f(xstar)) < 2e-6 and abs(f(xt) - f(xstar)) < 2e-6
            b_ev.append(eb); g_ev.append(eg); f_ev.append(ef); t_ev.append(et)
            b_err.append(abs(xb - xstar)); g_err.append(abs(xg - xstar)); f_err.append(abs(xf - xstar))

        red_vs_gs = (1.0 - sum(b_ev) / sum(g_ev)) * 100.0
        red_vs_fib = (1.0 - sum(b_ev) / sum(f_ev)) * 100.0
        red_vs_ts = (1.0 - sum(b_ev) / sum(t_ev)) * 100.0
        pt_gs = paired_t(g_ev, b_ev)
        pt_fib = paired_t(f_ev, b_ev)
        b_mean = float(np.mean(b_ev))
        b_std = float(np.std(b_ev, ddof=1))
        ci_half = T_CRIT * b_std / math.sqrt(len(SEEDS))
        summary[reg] = {
            "brent_evals_mean": b_mean, "brent_evals_std": b_std,
            "brent_evals_ci95": [b_mean - ci_half, b_mean + ci_half],
            "golden_evals_mean": float(np.mean(g_ev)), "golden_evals_std": float(np.std(g_ev, ddof=1)),
            "fib_evals_mean": float(np.mean(f_ev)), "fib_evals_std": float(np.std(f_ev, ddof=1)),
            "ternary_evals_mean": float(np.mean(t_ev)), "ternary_evals_std": float(np.std(t_ev, ddof=1)),
            "brent_mean_x_err": float(np.mean(b_err)),
            "golden_mean_x_err": float(np.mean(g_err)),
            "fib_mean_x_err": float(np.mean(f_err)),
            "brent_vs_golden_reduction_pct": red_vs_gs,
            "brent_vs_fib_reduction_pct": red_vs_fib,
            "brent_vs_ternary_reduction_pct": red_vs_ts,
            "paired_t_golden_minus_brent": pt_gs,
            "paired_t_fib_minus_brent": pt_fib,
            "meets_40pct_reduction": bool(red_vs_gs >= 40.0 and red_vs_fib >= 40.0 and pt_gs > T_CRIT and pt_fib > T_CRIT),
        }

    sm_ok = summary["smooth_unimodal"]["meets_40pct_reduction"]
    ns_ok = summary["nonsmooth_v"]["meets_40pct_reduction"]
    fq_ok = summary["flat_quartic"]["meets_40pct_reduction"]
    verdict = "成立" if (sm_ok and ns_ok and fq_ok) else ("有条件成立" if sm_ok else "已否证")

    res = {
        "experiment": "P15 Brent 1D Parabolic Minimization vs Golden-Section, Fibonacci & Ternary Search",
        "tol": TOL, "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT,
        "verdict": verdict,
        "regimes": summary,
    }
    (out_dir / "experiment_results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(9.0, 4.9), dpi=140)
    x = np.arange(len(regimes))
    width = 0.2
    labels = ["Smooth Unimodal\n(f''(x*) > 0)", "Non-Smooth V-Shape\n(|x - x*| kink)", "Flat-Valley Quartic\n((x - x*)^4, f''=0)"]
    max_y = 0.0
    for i, (key, name, color) in enumerate([
        ("brent", "Brent's Method", "#0284c7"),
        ("golden", "Golden-Section", "#10b981"),
        ("fib", "Fibonacci Search", "#7c3aed"),
        ("ternary", "Ternary Search", "#f59e0b"),
    ]):
        means = [summary[r][f"{key}_evals_mean"] for r in regimes]
        stds = [summary[r][f"{key}_evals_std"] for r in regimes]
        bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=2.5, label=name, color=color, alpha=0.9)
        for b, m, sd in zip(bars, means, stds):
            max_y = max(max_y, m + sd)
            ax.text(b.get_x() + b.get_width() / 2, m + sd + 1.0, f"{m:.1f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylabel("Function Evaluations to Tolerance 1e-6 (lower is better)")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    ax.set_title(f"Brent 1D vs Golden-Section, Fibonacci & Ternary Search (12 seeds) | Verdict: {en_v}", fontsize=10.0)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_ylim(0, max_y * 1.22)
    ax.legend(frameon=True, fontsize=8.2, ncol=4, loc="upper center")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P15_DONE verdict={verdict}")
    for r in regimes:
        s = summary[r]
        print(f"  {r}: Brent={s['brent_evals_mean']:.1f}±{s['brent_evals_std']:.1f} Golden={s['golden_evals_mean']:.1f} Fib={s['fib_evals_mean']:.1f} Ternary={s['ternary_evals_mean']:.1f} red_GS={s['brent_vs_golden_reduction_pct']:+.1f}% red_Fib={s['brent_vs_fib_reduction_pct']:+.1f}% t_GS={s['paired_t_golden_minus_brent']:+.2f}")


if __name__ == "__main__":
    main()
