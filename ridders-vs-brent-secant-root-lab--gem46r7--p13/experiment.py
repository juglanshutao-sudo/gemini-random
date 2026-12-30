#!/usr/bin/env python3
"""Exploratory Benchmark (P13): Ridders vs Brent, Illinois (Modified Regula Falsi) & Bisection at exact B=8 function evals."""

import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4601, 4613))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}

def paired_t(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    m = float(np.mean(diff))
    s = float(np.std(diff, ddof=1))
    if s < 1e-15:
        t = 0.0 if abs(m) < 1e-15 else math.copysign(999.0, m)
    else:
        t = m / (s / math.sqrt(n))
    return m, s, t

def plot_two_regime_bars(out_path, title, ylabel, regimes, methods, summary):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    colors = ["#0284c7", "#f59e0b", "#10b981", "#8b5cf6"]
    for ax, reg in zip(axes, regimes):
        means = [summary[reg][m]["mean"] for m in methods]
        stds = [summary[reg][m]["std"] for m in methods]
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors[:len(methods)], alpha=0.88, edgecolor="#1e293b", linewidth=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=16, ha="right", fontsize=9)
        ax.set_title(reg, fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.axhline(0, color="#475569", linewidth=0.8)
        lo = min(m - s for m, s in zip(means, stds))
        hi = max(m + s for m, s in zip(means, stds))
        span = max(hi - lo, 1.0)
        ax.set_ylim(lo - 0.24 * span, hi + 0.24 * span)
        for idx, (m, s) in enumerate(zip(means, stds)):
            if m < 0:
                y_txt = m - s - 0.04 * span
                va = "top"
            else:
                y_txt = m + s + 0.04 * span
                va = "bottom"
            ax.text(idx, y_txt, f"{m:.2f}", ha="center", va=va, fontsize=8.5, fontweight="bold", color="#0f172a")
    fig.suptitle(title, fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=140)
    plt.close(fig)


def run_bisection(f, a, b, budget):
    fa, fb = f(a), f(b); evals = 2
    best_x, best_f = (a, abs(fa)) if abs(fa) < abs(fb) else (b, abs(fb))
    while evals < budget:
        x = 0.5 * (a + b)
        fx = f(x); evals += 1
        if abs(fx) < best_f: best_f, best_x = abs(fx), x
        if fx == 0.0: break
        if fa * fx < 0:
            b, fb = x, fx
        else:
            a, fa = x, fx
    return best_x

def run_illinois(f, a, b, budget):
    fa, fb = f(a), f(b); evals = 2
    best_x, best_f = (a, abs(fa)) if abs(fa) < abs(fb) else (b, abs(fb))
    side = 0
    while evals < budget:
        if abs(fb - fa) < 1e-15:
            x = 0.5 * (a + b)
        else:
            x = (a * fb - b * fa) / (fb - fa)
        fx = f(x); evals += 1
        if abs(fx) < best_f: best_f, best_x = abs(fx), x
        if fx == 0.0: break
        if fa * fx < 0:
            b, fb = x, fx
            if side == -1: fa *= 0.5
            side = -1
        else:
            a, fa = x, fx
            if side == 1: fb *= 0.5
            side = 1
    return best_x

def run_ridders(f, a, b, budget):
    fa, fb = f(a), f(b); evals = 2
    best_x = a if abs(fa) < abs(fb) else b
    best_f = min(abs(fa), abs(fb))
    while evals + 2 <= budget:
        m = 0.5 * (a + b)
        fm = f(m); evals += 1
        if abs(fm) < best_f: best_f, best_x = abs(fm), m
        s = math.sqrt(max(0.0, fm * fm - fa * fb))
        if s == 0.0: break
        sgn = 1.0 if fa >= fb else -1.0
        x = m + (m - a) * sgn * fm / s
        fx = f(x); evals += 1
        if abs(fx) < best_f: best_f, best_x = abs(fx), x
        if fx == 0.0: break
        if fm * fx < 0:
            a, fa, b, fb = m, fm, x, fx
        elif fa * fx < 0:
            b, fb = x, fx
        else:
            a, fa = x, fx
    return best_x

def run_brent(f, a, b, budget):
    fa, fb = f(a), f(b); evals = 2
    if abs(fa) < abs(fb):
        a, b = b, a; fa, fb = fb, fa
    best_x, best_f = b, abs(fb)
    c, fc = a, fa
    mflag = True
    d = c
    while evals < budget:
        if fa != fc and fb != fc:
            s = (a*fb*fc/((fa-fb)*(fa-fc)) + b*fa*fc/((fb-fa)*(fb-fc)) + c*fa*fb/((fc-fa)*(fc-fb)))
        else:
            s = b - fb * (b - a) / (fb - fa) if abs(fb - fa) > 1e-15 else 0.5 * (a + b)
        cond1 = not ((3*a + b)/4 <= s <= b or b <= s <= (3*a + b)/4)
        cond2 = mflag and abs(s - b) >= abs(b - c) / 2
        cond3 = (not mflag) and abs(s - b) >= abs(c - d) / 2
        if cond1 or cond2 or cond3:
            s = 0.5 * (a + b); mflag = True
        else:
            mflag = False
        fs = f(s); evals += 1
        if abs(fs) < best_f: best_f, best_x = abs(fs), s
        d = c; c, fc = b, fb
        if fa * fs < 0:
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a; fa, fb = fb, fa
        if fb == 0.0: break
    return best_x

def run():
    BUDGET = 8
    methods = ["Ridders", "Brent", "Illinois", "Bisection"]
    regimes = ["steep_exponential", "mild_polynomial"]
    raw = {r: {m: [] for m in methods} for r in regimes}
    censor = {r: {m: 0 for m in methods} for r in regimes}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        r1 = rng.uniform(0.15, 0.85)
        k1 = rng.uniform(6.0, 10.0)
        f1 = lambda x, r=r1, k=k1: math.exp(k * (x - r)) - 1.0

        r2 = rng.uniform(0.15, 0.85)
        c2 = rng.uniform(5.5, 9.5)
        f2 = lambda x, r=r2, c=c2: (x - r) + c * ((x - r) ** 3) + 2.8 * ((x - r) ** 2)

        for reg, fn, rtrue in [("steep_exponential", f1, r1), ("mild_polynomial", f2, r2)]:
            sols = {
                "Ridders": run_ridders(fn, 0.0, 1.0, BUDGET),
                "Brent": run_brent(fn, 0.0, 1.0, BUDGET),
                "Illinois": run_illinois(fn, 0.0, 1.0, BUDGET),
                "Bisection": run_bisection(fn, 0.0, 1.0, BUDGET),
            }
            for m, xhat in sols.items():
                err = abs(xhat - rtrue)
                if err < 1e-15:
                    censor[reg][m] += 1
                    err = 1e-15
                raw[reg][m].append(math.log10(err))

    summary, ttests, wins = {}, {}, {}
    for reg in regimes:
        summary[reg] = {m: {"mean": float(np.mean(raw[reg][m])), "std": float(np.std(raw[reg][m], ddof=1)), "median": float(np.median(raw[reg][m])), "iqr": float(np.percentile(raw[reg][m], 75) - np.percentile(raw[reg][m], 25)), "censored": censor[reg][m]} for m in methods}
        ttests[reg] = {}
        w_cnt = 0
        for b in methods[1:]:
            dm, ds, t = paired_t(raw[reg]["Ridders"], raw[reg][b])
            sig = (dm < -1e-3 and t < -T_CRIT_DF11)
            if sig: w_cnt += 1
            ttests[reg][f"Ridders_vs_{b}"] = {"diff_mean": round(dm, 4), "t_stat": round(t, 3), "sig_better": sig}
        wins[reg] = f"{w_cnt}/3"

    w1 = int(wins["steep_exponential"].split("/")[0])
    w2 = int(wins["mild_polynomial"].split("/")[0])
    if w1 == 3 and w2 == 3:
        verdict = "成立"
    elif w1 == 3 or w2 == 3:
        verdict = "有条件成立"
    elif w1 >= 1 or w2 >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "P13_ridders_vs_brent_root",
        "budget": f"Exact B={BUDGET} function evaluations per method on [0, 1]",
        "seeds": SEEDS,
        "metric": "log10(|x_hat - r*|) (lower is better)",
        "summary": summary,
        "paired_t_tests": ttests,
        "wins": wins,
        "official_verdict": verdict,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    plot_two_regime_bars(os.path.join(out_dir, "benchmark_plot.png"),
                         f"P13: Ridders vs Brent / Illinois / Bisection (B={BUDGET} evals, 12 Seeds) - {VERDICT_EN[verdict]}",
                         "log10(|Root Error|) [lower is better]", regimes, methods, summary)
    print("P13:", verdict, wins, {r: {m: round(summary[r][m]["mean"], 2) for m in methods} for r in regimes})

if __name__ == "__main__":
    run()
