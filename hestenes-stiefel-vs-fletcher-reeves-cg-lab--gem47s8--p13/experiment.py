#!/usr/bin/env python3
"""Exploratory R&D Lab (P13, V3): Hestenes-Stiefel+ (HS+) Nonlinear CG vs
Fletcher-Reeves (FR), Dai-Yuan (DY), and Steepest Descent (GD).

Evaluates 12 fixed seeds (4701..4712) under a STRICT EQUAL gradient-evaluation budget
(max_evals=180 calls to f_and_g) with Strong Wolfe zoom line search across two
smooth non-quadratic unconstrained optimization regimes (d=16, exact f*=0):
1. nonquad_quartic: strongly convex quadratic + quartic coupling perturbation.
2. curved_valley: multidimensional coupled Rosenbrock-like curved valley.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(4701, 4713))
T_CRIT = 2.201
FLOOR = 1e-14


def make_quartic_problem(rng, d: int):
    q, _ = np.linalg.qr(rng.standard_normal((d, d)))
    eigs = np.geomspace(1.0, 25.0, d)
    H = (q * eigs) @ q.T
    w = rng.uniform(0.5, 1.5, size=d)

    def f_and_g(x):
        hx = H @ x
        val = 0.5 * float(np.dot(x, hx)) + 0.25 * float(np.sum(w * (x ** 4)))
        grad = hx + w * (x ** 3)
        return val, grad

    x0 = rng.standard_normal(d) * 1.5
    return f_and_g, x0


def make_valley_problem(rng, d: int):
    a = rng.uniform(8.0, 16.0, size=d // 2)

    def f_and_g(x):
        val = 0.0
        g = np.zeros_like(x)
        for k in range(d // 2):
            x1, x2 = x[2 * k], x[2 * k + 1]
            ak = a[k]
            t1 = x2 - x1 * x1
            t2 = 1.0 - x1
            val += ak * t1 * t1 + t2 * t2
            g[2 * k] = -4.0 * ak * x1 * t1 - 2.0 * t2
            g[2 * k + 1] = 2.0 * ak * t1
        return float(val), g

    x0 = np.ones(d) + rng.uniform(-1.4, 1.4, size=d)
    return f_and_g, x0


def strong_wolfe_line_search(eval_fn, x, f0, g0, p, budget_left: int, c1=1e-4, c2=0.1):
    """Standard Nocedal-Wright Strong Wolfe bracket + zoom line search with strict eval cap."""
    gp0 = float(np.dot(g0, p))
    if gp0 >= 0.0:
        p = -g0
        gp0 = float(np.dot(g0, p))

    used = 0
    best = (x, f0, g0)

    def query(a):
        nonlocal used, best
        used += 1
        xn = x + a * p
        fn, gn = eval_fn(xn)
        if math.isfinite(fn) and fn < best[1]:
            best = (xn, fn, gn)
        return xn, fn, gn

    def zoom(alo, flo, glo, ahi, fhi):
        nonlocal used
        for _ in range(10):
            if used >= budget_left:
                return best
            aj = 0.5 * (alo + ahi)
            xj, fj, gj = query(aj)
            if not math.isfinite(fj) or fj > f0 + c1 * aj * gp0 or fj >= flo:
                ahi, fhi = aj, fj
            else:
                gpj = float(np.dot(gj, p))
                if abs(gpj) <= -c2 * gp0:
                    return xj, fj, gj
                if gpj * (ahi - alo) >= 0.0:
                    ahi, fhi = alo, flo
                alo, flo, glo = aj, fj, gj
        return best

    a_prev, f_prev, g_prev = 0.0, f0, g0
    a_curr = 1.0
    for i in range(12):
        if used >= budget_left:
            return (*best, p, used)
        xc, fc, gc = query(a_curr)
        if not math.isfinite(fc) or fc > f0 + c1 * a_curr * gp0 or (i > 0 and fc >= f_prev):
            xr, fr, gr = zoom(a_prev, f_prev, g_prev, a_curr, fc)
            return xr, fr, gr, p, used
        gpc = float(np.dot(gc, p))
        if abs(gpc) <= -c2 * gp0:
            return xc, fc, gc, p, used
        if gpc >= 0.0:
            xr, fr, gr = zoom(a_curr, fc, gc, a_prev, f_prev)
            return xr, fr, gr, p, used
        a_prev, f_prev, g_prev = a_curr, fc, gc
        a_curr = min(a_curr * 2.0, 16.0)
    return (*best, p, used)


def run_cg(f_and_g, x0, method: str, max_evals: int = 180):
    x = x0.copy()
    f, g = f_and_g(x)
    evals = 1
    p = -g.copy()
    while evals < max_evals:
        if float(np.dot(g, g)) < 1e-28:
            break
        xn, fn, gn, p_used, used = strong_wolfe_line_search(f_and_g, x, f, g, p, max_evals - evals)
        evals += used
        if fn >= f - 1e-18 and np.allclose(xn, x):
            break
        y = gn - g
        if method == "gd":
            beta = 0.0
        elif method == "hs+":
            denom = float(np.dot(p_used, y))
            beta = max(0.0, float(np.dot(gn, y)) / denom) if abs(denom) > 1e-24 else 0.0
        elif method == "fr":
            denom = float(np.dot(g, g))
            beta = float(np.dot(gn, gn)) / denom if denom > 1e-24 else 0.0
        elif method == "dy":
            denom = float(np.dot(p_used, y))
            beta = float(np.dot(gn, gn)) / denom if denom > 1e-24 else 0.0
        else:
            raise ValueError(method)
        p_next = -gn + beta * p_used
        if float(np.dot(gn, p_next)) >= 0.0:
            p_next = -gn
        x, f, g, p = xn, fn, gn, p_next
    return max(float(f), FLOOR), evals


def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    dm = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    if abs(dm) < 1e-9 or sd < 1e-12:
        return dm, 0.0
    return dm, float(dm / (sd / math.sqrt(len(d))))


def run_experiment():
    d, max_evals = 16, 180
    methods = ["hs+", "fr", "dy", "gd"]
    regimes = ("nonquad_quartic", "curved_valley")
    raw = {r: {m: [] for m in methods} for r in regimes}
    eval_counts = {r: {m: [] for m in methods} for r in regimes}
    censored = {r: {m: 0 for m in methods} for r in regimes}

    for seed in SEEDS:
        rng1 = np.random.default_rng(seed)
        fg1, x01 = make_quartic_problem(rng1, d)
        rng2 = np.random.default_rng(seed + 1000)
        fg2, x02 = make_valley_problem(rng2, d)
        for reg, (fg, x0) in (("nonquad_quartic", (fg1, x01)), ("curved_valley", (fg2, x02))):
            for m in methods:
                val, ev = run_cg(fg, x0, m, max_evals=max_evals)
                if val <= FLOOR:
                    censored[reg][m] += 1
                raw[reg][m].append(math.log10(val))
                eval_counts[reg][m].append(ev)

    stats = {}
    for reg in regimes:
        stats[reg] = {
            "means": {m: round(float(np.mean(raw[reg][m])), 4) for m in methods},
            "stds": {m: round(float(np.std(raw[reg][m], ddof=1)), 4) for m in methods},
            "mean_evals": {m: round(float(np.mean(eval_counts[reg][m])), 1) for m in methods},
            "censored": censored[reg],
            "paired_vs_hs": {},
        }
        for b in ("fr", "dy", "gd"):
            dm, tv = paired_t(raw[reg]["hs+"], raw[reg][b])
            stats[reg]["paired_vs_hs"][b] = {
                "diff_mean": round(dm, 4),
                "t_stat": round(tv, 4),
                "hs_beats": (dm < -1e-3 and tv < -T_CRIT),
                "hs_loses": (dm > 1e-3 and tv > T_CRIT),
            }

    r1_all = all(stats["nonquad_quartic"]["paired_vs_hs"][b]["hs_beats"] for b in ("fr", "dy", "gd"))
    r2_all = all(stats["curved_valley"]["paired_vs_hs"][b]["hs_beats"] for b in ("fr", "dy", "gd"))
    any_beat = any(stats[r]["paired_vs_hs"][b]["hs_beats"] for r in regimes for b in ("fr", "dy", "gd"))
    if r1_all and r2_all:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif r1_all or r2_all:
        verdict, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif any_beat:
        verdict, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict, verdict_en = "已否证", "REFUTED"

    out = {"dim": d, "max_evals": max_evals, "seeds": SEEDS, "t_crit_df11": T_CRIT, "verdict": verdict, "verdict_en": verdict_en, "regimes": stats}
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["Hestenes-Stiefel+ (HS+)", "Fletcher-Reeves", "Dai-Yuan", "Steepest Descent"]
    colors = ["#2563eb", "#0891b2", "#8b5cf6", "#ef4444"]
    titles = ["Regime 1: Non-Quadratic Quartic (d=16)", "Regime 2: Coupled Curved Valley (d=16)"]
    for ax, reg, title in zip(axes, regimes, titles):
        means = [stats[reg]["means"][m] for m in methods]
        stds = [stats[reg]["stds"][m] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=5, color=colors, alpha=0.88, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean log10(f(x) - f*)  (lower is better)")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="x", rotation=12)
        for bar, val in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, val - 0.15 if val < -0.5 else val + 0.08,
                    f"{val:.2f}", ha="center", va="top" if val < -0.5 else "bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle(f"P13 Nonlinear CG Benchmark V3 (d={d}, Strict {max_evals} Evals, Strong Wolfe) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13 V3 DONE | Verdict={verdict} ({verdict_en})")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_experiment()
