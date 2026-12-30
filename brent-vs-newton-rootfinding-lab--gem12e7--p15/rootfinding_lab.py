#!/usr/bin/env python3
"""Exploratory R&D Lab (P15): 1D Root-Finding Efficiency & Robustness — Bisection vs Newton-Raphson vs Secant vs Brent's Method.

Preregistered Hypotheses:
- H1 (Smooth Well-Conditioned Roots): Across 12 randomized smooth convex functions on [0, 3], both
  Newton-Raphson and Brent's method reach |f(x)| <= 1e-12 in >= 75% fewer function evaluations than Bisection.
- H2 (Steep Sigmoid / Flat-Tail Stress Regime): On 12 randomized steep-sigmoid brackets
  f(x) = tanh(15*(x - r)) on [0, 1] starting from endpoint x0=0.0, Newton-Raphson fails/diverges on >= 80%
  of seeds, whereas Brent's method converges on 100% of seeds in <= 20 evaluations (>= 50% fewer than Bisection).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def solve_bisection(f, a: float, b: float, tol: float = 1e-12, max_iter: int = 120) -> tuple[bool, int, int, float]:
    fa, fb = f(a), f(b)
    evals = 2
    if fa * fb > 0:
        return False, evals, 0, float("nan")
    for it in range(1, max_iter + 1):
        m = 0.5 * (a + b)
        fm = f(m)
        evals += 1
        if abs(fm) <= tol:
            return True, evals, it, m
        if abs(b - a) <= 1e-15:
            return abs(fm) <= tol * 10, evals, it, m
        if fa * fm <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return False, evals, max_iter, 0.5 * (a + b)


def solve_newton(f, df, x0: float, tol: float = 1e-12, max_iter: int = 60) -> tuple[bool, int, int, float]:
    x = x0
    evals = 0
    for it in range(1, max_iter + 1):
        fx = f(x)
        evals += 1
        if not math.isfinite(fx) or abs(x) > 1e6:
            return False, evals, it, float("nan")
        if abs(fx) <= tol:
            return True, evals, it, x
        dfx = df(x)
        evals += 1  # count derivative evaluation 1:1 with f(x)
        if abs(dfx) < 1e-14 or not math.isfinite(dfx):
            return False, evals, it, float("nan")
        x = x - fx / dfx
    return False, evals, max_iter, x


def solve_secant(f, x0: float, x1: float, tol: float = 1e-12, max_iter: int = 80) -> tuple[bool, int, int, float]:
    f0, f1 = f(x0), f(x1)
    evals = 2
    for it in range(1, max_iter + 1):
        if abs(f1) <= tol:
            return True, evals, it - 1, x1
        if abs(f1 - f0) < 1e-15 or not math.isfinite(f1):
            return False, evals, it, float("nan")
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        if not math.isfinite(x2) or abs(x2) > 1e6:
            return False, evals, it, float("nan")
        x0, f0, x1 = x1, f1, x2
        f1 = f(x1)
        evals += 1
    return False, evals, max_iter, x1


def solve_brent(f, a: float, b: float, tol: float = 1e-12, max_iter: int = 100) -> tuple[bool, int, int, float]:
    fa, fb = f(a), f(b)
    evals = 2
    if fa * fb > 0:
        return False, evals, 0, float("nan")
    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa
    c, fc = a, fa
    mflag = True
    d = 0.0
    for it in range(1, max_iter + 1):
        if abs(fb) <= tol:
            return True, evals, it - 1, b
        if abs(b - a) <= 1e-15:
            return abs(fb) <= tol * 10, evals, it - 1, b
        if fa != fc and fb != fc and abs(fa - fb) > 1e-30 and abs(fa - fc) > 1e-30 and abs(fb - fc) > 1e-30:
            s = (
                a * fb * fc / ((fa - fb) * (fa - fc))
                + b * fa * fc / ((fb - fa) * (fb - fc))
                + c * fa * fb / ((fc - fa) * (fc - fb))
            )
        elif abs(fb - fa) > 1e-30:
            s = b - fb * (b - a) / (fb - fa)
        else:
            s = 0.5 * (a + b)
        cond1 = not ((3 * a + b) / 4 < s < b or b < s < (3 * a + b) / 4)
        cond2 = mflag and abs(s - b) >= abs(b - c) / 2
        cond3 = (not mflag) and abs(s - b) >= abs(c - d) / 2
        cond4 = mflag and abs(b - c) < tol
        cond5 = (not mflag) and abs(c - d) < tol
        if cond1 or cond2 or cond3 or cond4 or cond5:
            s = 0.5 * (a + b)
            mflag = True
        else:
            mflag = False
        fs = f(s)
        evals += 1
        d, c, fc = c, b, fb
        if fa * fs < 0:
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a
            fa, fb = fb, fa
    return False, evals, max_iter, b


def run_experiment(n_seeds: int = 12) -> dict:
    regimes = ["smooth_convex", "steep_sigmoid"]
    methods = ["Bisection", "Newton_Raphson", "Newton_Midpoint", "Secant", "Brent"]
    raw_ok = {r: {m: [] for m in methods} for r in regimes}
    raw_ev = {r: {m: [] for m in methods} for r in regimes}
    raw_it = {r: {m: [] for m in methods} for r in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(1215 + seed)
        c = float(rng.uniform(0.6, 1.3))
        r_sm = float(rng.uniform(0.5, 2.5))
        target = math.exp(c * r_sm)
        f_sm = lambda x, c=c, t=target: math.exp(c * x) - t
        df_sm = lambda x, c=c: c * math.exp(c * x)

        r_sg = float(rng.uniform(0.35, 0.75))
        f_sg = lambda x, r=r_sg: math.tanh(15.0 * (x - r))
        df_sg = lambda x, r=r_sg: 0.0 if abs(15.0 * (x - r)) > 350.0 else 15.0 / (math.cosh(15.0 * (x - r)) ** 2)

        for reg, fn, dfn, a, b in [
            ("smooth_convex", f_sm, df_sm, 0.0, 3.0),
            ("steep_sigmoid", f_sg, df_sg, 0.0, 1.0),
        ]:
            for m, res in [
                ("Bisection", solve_bisection(fn, a, b)),
                ("Newton_Raphson", solve_newton(fn, dfn, a)),
                ("Newton_Midpoint", solve_newton(fn, dfn, 0.5 * (a + b))),
                ("Secant", solve_secant(fn, a, b)),
                ("Brent", solve_brent(fn, a, b)),
            ]:
                ok, ev, it, _ = res
                raw_ok[reg][m].append(100.0 if ok else 0.0)
                if ok:
                    raw_ev[reg][m].append(ev)
                    raw_it[reg][m].append(it)

    summary: dict = {"config": {"n_seeds": n_seeds, "tol": 1e-12, "stopping": "uniform_residual_abs_fx_le_tol"}, "regimes": {}}
    for reg in regimes:
        summary["regimes"][reg] = {}
        for m in methods:
            evs = raw_ev[reg][m]
            its = raw_it[reg][m]
            summary["regimes"][reg][m] = {
                "success_rate_pct": round(float(np.mean(raw_ok[reg][m])), 1),
                "mean_evals_if_ok": round(float(np.mean(evs)), 2) if evs else None,
                "std_evals_if_ok": round(float(np.std(evs, ddof=1)), 2) if len(evs) > 1 else 0.0,
                "mean_iters_if_ok": round(float(np.mean(its)), 2) if its else None,
            }

    bi_sm = summary["regimes"]["smooth_convex"]["Bisection"]["mean_evals_if_ok"]
    nw_sm = summary["regimes"]["smooth_convex"]["Newton_Raphson"]["mean_evals_if_ok"]
    br_sm = summary["regimes"]["smooth_convex"]["Brent"]["mean_evals_if_ok"]

    bi_sg = summary["regimes"]["steep_sigmoid"]["Bisection"]["mean_evals_if_ok"]
    br_sg = summary["regimes"]["steep_sigmoid"]["Brent"]["mean_evals_if_ok"]
    nw_fail_sg = 100.0 - summary["regimes"]["steep_sigmoid"]["Newton_Raphson"]["success_rate_pct"]
    nw_mid_ok_sg = summary["regimes"]["steep_sigmoid"]["Newton_Midpoint"]["success_rate_pct"]

    summary["derived"] = {
        "h1_newton_eval_cut_vs_bisection_smooth_pct": round((1.0 - nw_sm / bi_sm) * 100.0, 2),
        "h1_brent_eval_cut_vs_bisection_smooth_pct": round((1.0 - br_sm / bi_sm) * 100.0, 2),
        "h2_newton_fail_rate_sigmoid_pct": round(nw_fail_sg, 1),
        "h2_brent_success_rate_sigmoid_pct": summary["regimes"]["steep_sigmoid"]["Brent"]["success_rate_pct"],
        "h2_brent_mean_evals_sigmoid": br_sg,
        "h2_brent_eval_cut_vs_bisection_sigmoid_pct": round((1.0 - br_sg / bi_sg) * 100.0, 2),
        "diag_newton_midpoint_success_rate_sigmoid_pct": nw_mid_ok_sg,
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    methods = ["Bisection", "Newton_Raphson", "Newton_Midpoint", "Secant", "Brent"]
    labels = ["Bisection", "Newton\n(x0=a)", "Newton\n(x0=mid)", "Secant", "Brent's\nMethod"]
    cols = ["#94a3b8", "#dc2626", "#9333ea", "#f59e0b", "#2563eb"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), dpi=140)

    ev_sm = [summary["regimes"]["smooth_convex"][m]["mean_evals_if_ok"] or 0 for m in methods]
    bars1 = ax1.bar(labels, ev_sm, color=cols)
    max_ev = max(ev_sm)
    for b, y in zip(bars1, ev_sm):
        ax1.text(b.get_x() + b.get_width() / 2.0, y + max_ev * 0.025, f"{y:.1f}", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax1.set_ylim(0, max_ev * 1.18)
    ax1.set_ylabel("Total Evals (f + df) to |f(x)| ≤ 1e-12")
    ax1.set_title("Smooth Convex Regime (All 100% Converged)", fontsize=10.0, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    ok_sg = [summary["regimes"]["steep_sigmoid"][m]["success_rate_pct"] for m in methods]
    bars2 = ax2.bar(labels, ok_sg, color=cols)
    for b, y, m in zip(bars2, ok_sg, methods):
        ev = summary["regimes"]["steep_sigmoid"][m]["mean_evals_if_ok"]
        txt = f"{y:.0f}%\n({ev:.1f} ev)" if ev is not None else f"{y:.0f}%\n(div)"
        ax2.text(b.get_x() + b.get_width() / 2.0, y + 2.5, txt, ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax2.set_ylabel("Convergence Success Rate (%)")
    ax2.set_ylim(0, 126)
    ax2.set_title("Steep Sigmoid Stress Regime (tanh(15(x-r)))", fontsize=10.0, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("1D Root-Finding Efficiency & Robustness: Uniform |f(x)| ≤ 1e-12 Stopping (12 Seeds)", fontsize=10.6, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    f = lambda x: x * x - 2.0
    df = lambda x: 2.0 * x
    ok_b, ev_b, _, rb = solve_brent(f, 0.0, 2.0)
    ok_n, ev_n, _, rn = solve_newton(f, df, 2.0)
    assert ok_b and ok_n and abs(rb - math.sqrt(2)) < 1e-11 and abs(rn - math.sqrt(2)) < 1e-11
    print(f"rootfinding_lab self-test: PASS (sqrt(2): Brent={ev_b} evals, Newton={ev_n} evals)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
