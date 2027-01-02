#!/usr/bin/env python3
"""
Exploratory R&D Experiment (Batch 108, P12 — V3):
Halley's 3rd-Order Root Finder vs Newton-Raphson, Secant, and Bisection
across Simple-Root and Multiple-Root Regimes (12 seeds, df=11).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(10801, 10813))
TOL = 1e-12
MAX_ITER = 200
T_CRIT_DF11 = 2.201


def solve_halley(f, df, d2f, x0: float) -> tuple[int, int, bool]:
    x = x0
    evals = 0
    for it in range(1, MAX_ITER + 1):
        fx = f(x)
        evals += 1
        if abs(fx) < TOL:
            return it - 1, evals, True
        dfx = df(x)
        d2fx = d2f(x)
        evals += 2
        denom = 2.0 * dfx * dfx - fx * d2fx
        if abs(denom) < 1e-18:
            return it, evals, False
        x_next = x - (2.0 * fx * dfx) / denom
        if not math.isfinite(x_next) or abs(x_next) > 1e6:
            return it, evals, False
        if abs(x_next - x) < TOL:
            fx_next = f(x_next)
            evals += 1
            if abs(fx_next) < TOL:
                return it, evals, True
        x = x_next
    evals += 1
    return MAX_ITER, evals, abs(f(x)) < TOL


def solve_newton(f, df, x0: float) -> tuple[int, int, bool]:
    x = x0
    evals = 0
    for it in range(1, MAX_ITER + 1):
        fx = f(x)
        evals += 1
        if abs(fx) < TOL:
            return it - 1, evals, True
        dfx = df(x)
        evals += 1
        if abs(dfx) < 1e-18:
            return it, evals, False
        x_next = x - fx / dfx
        if not math.isfinite(x_next) or abs(x_next) > 1e6:
            return it, evals, False
        if abs(x_next - x) < TOL:
            fx_next = f(x_next)
            evals += 1
            if abs(fx_next) < TOL:
                return it, evals, True
        x = x_next
    evals += 1
    return MAX_ITER, evals, abs(f(x)) < TOL


def solve_secant(f, x0: float, x1: float) -> tuple[int, int, bool]:
    f0 = f(x0)
    f1 = f(x1)
    evals = 2
    for it in range(1, MAX_ITER + 1):
        if abs(f1) < TOL:
            return it - 1, evals, True
        denom = f1 - f0
        if abs(denom) < 1e-18:
            return it, evals, False
        x2 = x1 - f1 * (x1 - x0) / denom
        if not math.isfinite(x2) or abs(x2) > 1e6:
            return it, evals, False
        f2 = f(x2)
        evals += 1
        if abs(x2 - x1) < TOL and abs(f2) < TOL:
            return it, evals, True
        x0, f0 = x1, f1
        x1, f1 = x2, f2
    return MAX_ITER, evals, abs(f1) < TOL


def _same_sign(u: float, v: float) -> bool:
    return (u > 0.0 and v > 0.0) or (u < 0.0 and v < 0.0)


def solve_bisection(f, a: float, b: float) -> tuple[int, int, bool]:
    """Strict bracket-width stopping criterion: 0.5*(b-a) < TOL (immune to flat-residual early stop)."""
    fa = f(a)
    fb = f(b)
    evals = 2
    if fa == 0.0 or fb == 0.0:
        return 0, evals, True
    if _same_sign(fa, fb):
        return MAX_ITER, evals, False
    for it in range(1, MAX_ITER + 1):
        m = 0.5 * (a + b)
        fm = f(m)
        evals += 1
        if fm == 0.0 or 0.5 * (b - a) < TOL:
            return it, evals, True
        if _same_sign(fa, fm):
            a, fa = m, fm
        else:
            b, fb = m, fm
    return MAX_ITER, evals, False


def paired_t_test(a: list[float], b: list[float]) -> dict[str, float | bool]:
    diffs = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(diffs)
    mean_d = float(np.mean(diffs))
    sd_d = float(np.std(diffs, ddof=1))
    if sd_d == 0.0:
        t_stat = 0.0 if mean_d == 0.0 else math.copysign(1e6, mean_d)
        sig = mean_d != 0.0
    else:
        se = sd_d / math.sqrt(n)
        t_stat = mean_d / se
        sig = abs(t_stat) > T_CRIT_DF11
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "df": n - 1,
        "t_crit": T_CRIT_DF11,
        "significant": sig,
    }


def run() -> None:
    out_dir = Path(__file__).resolve().parent

    simple_problems = [
        (
            "exp_quad",
            lambda x: math.exp(x) - 3.0 * x * x - 1.0,
            lambda x: math.exp(x) - 6.0 * x,
            lambda x: math.exp(x) - 6.0,
            3.0, 4.5,
        ),
        (
            "cos_cubic",
            lambda x: math.cos(x) - x ** 3,
            lambda x: -math.sin(x) - 3.0 * x * x,
            lambda x: -math.cos(x) - 6.0 * x,
            0.5, 1.5,
        ),
        (
            "cubic_poly",
            lambda x: x ** 3 - 2.0 * x - 5.0,
            lambda x: 3.0 * x * x - 2.0,
            lambda x: 6.0 * x,
            1.5, 3.0,
        ),
    ]

    # Multiple-root stress problem: f(x) = (x - 1.5)^3 * exp(0.2*x) (multiplicity m = 3)
    def f_mult(x: float) -> float:
        return ((x - 1.5) ** 3) * math.exp(0.2 * x)

    def df_mult(x: float) -> float:
        u = x - 1.5
        return (3.0 * u * u + 0.2 * u ** 3) * math.exp(0.2 * x)

    def d2f_mult(x: float) -> float:
        u = x - 1.5
        return (6.0 * u + 1.2 * u * u + 0.04 * u ** 3) * math.exp(0.2 * x)

    methods = ["Halley", "Newton", "Secant", "Bisection"]
    simple_iters = {m: [] for m in methods}
    simple_evals = {m: [] for m in methods}
    mult_iters = {m: [] for m in methods}
    mult_evals = {m: [] for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        s_it = {m: [] for m in methods}
        s_ev = {m: [] for m in methods}
        for _, f, df, d2f, a, b in simple_problems:
            x0 = float(rng.uniform(a + 0.1 * (b - a), b - 0.1 * (b - a)))
            x1 = x0 + 0.08 * (b - a)
            it, ev, ok = solve_halley(f, df, d2f, x0)
            assert ok
            s_it["Halley"].append(it); s_ev["Halley"].append(ev)
            it, ev, ok = solve_newton(f, df, x0)
            assert ok
            s_it["Newton"].append(it); s_ev["Newton"].append(ev)
            it, ev, ok = solve_secant(f, x0, x1)
            assert ok
            s_it["Secant"].append(it); s_ev["Secant"].append(ev)
            it, ev, ok = solve_bisection(f, a, b)
            assert ok
            s_it["Bisection"].append(it); s_ev["Bisection"].append(ev)
        for m in methods:
            simple_iters[m].append(float(np.mean(s_it[m])))
            simple_evals[m].append(float(np.mean(s_ev[m])))

        # Multiple-root regime (m=3 at x=1.5)
        x0_m = float(rng.uniform(1.9, 2.5))
        x1_m = x0_m + 0.1
        it_h, ev_h, ok_h = solve_halley(f_mult, df_mult, d2f_mult, x0_m)
        it_n, ev_n, ok_n = solve_newton(f_mult, df_mult, x0_m)
        it_s, ev_s, ok_s = solve_secant(f_mult, x0_m, x1_m)
        it_b, ev_b, ok_b = solve_bisection(f_mult, 0.8, 2.6)
        assert ok_h and ok_n and ok_s and ok_b, f"Multiple-root convergence failure: {(ok_h, ok_n, ok_s, ok_b)}"
        mult_iters["Halley"].append(float(it_h)); mult_evals["Halley"].append(float(ev_h))
        mult_iters["Newton"].append(float(it_n)); mult_evals["Newton"].append(float(ev_n))
        mult_iters["Secant"].append(float(it_s)); mult_evals["Secant"].append(float(ev_s))
        mult_iters["Bisection"].append(float(it_b)); mult_evals["Bisection"].append(float(ev_b))

    t_iter_h_vs_n = paired_t_test(simple_iters["Halley"], simple_iters["Newton"])
    t_eval_h_vs_s = paired_t_test(simple_evals["Halley"], simple_evals["Secant"])
    t_eval_h_vs_n = paired_t_test(simple_evals["Halley"], simple_evals["Newton"])
    t_mult_h_vs_n = paired_t_test(mult_iters["Halley"], mult_iters["Newton"])

    wins_iter = t_iter_h_vs_n["significant"] and t_iter_h_vs_n["mean_diff"] < 0
    loses_eval_to_secant = t_eval_h_vs_s["significant"] and t_eval_h_vs_s["mean_diff"] > 0
    if not wins_iter:
        verdict = "已否证"
    elif loses_eval_to_secant:
        verdict = "有条件成立"
    else:
        verdict = "成立"

    summary = {
        "simple_root": {
            m: {
                "iters_mean": float(np.mean(simple_iters[m])),
                "iters_std": float(np.std(simple_iters[m], ddof=1)),
                "evals_mean": float(np.mean(simple_evals[m])),
                "evals_std": float(np.std(simple_evals[m], ddof=1)),
            }
            for m in methods
        },
        "multiple_root_m3": {
            m: {
                "iters_mean": float(np.mean(mult_iters[m])),
                "iters_std": float(np.std(mult_iters[m], ddof=1)),
                "evals_mean": float(np.mean(mult_evals[m])),
                "evals_std": float(np.std(mult_evals[m], ddof=1)),
            }
            for m in methods
        },
    }

    payload = {
        "experiment": "halley-vs-newton-secant-bisection-root-lab",
        "seeds": SEEDS,
        "tol": TOL,
        "verdict": verdict,
        "tests": {
            "simple_iters_halley_vs_newton": t_iter_h_vs_n,
            "simple_evals_halley_vs_newton": t_eval_h_vs_n,
            "simple_evals_halley_vs_secant": t_eval_h_vs_s,
            "mult_iters_halley_vs_newton": t_mult_h_vs_n,
        },
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    colors = {"Halley": "#0284c7", "Newton": "#16a34a", "Secant": "#f59e0b", "Bisection": "#dc2626"}

    ax = axes[0]
    ax.bar(methods, [summary["simple_root"][m]["iters_mean"] for m in methods],
           yerr=[summary["simple_root"][m]["iters_std"] for m in methods], capsize=4,
           color=[colors[m] for m in methods], alpha=0.88)
    ax.set_ylabel("Mean Iterations to 1e-12")
    ax.set_title("Simple Roots: Iteration Count")
    ax.grid(True, axis="y", alpha=0.3)

    ax = axes[1]
    ax.bar(methods, [summary["simple_root"][m]["evals_mean"] for m in methods],
           yerr=[summary["simple_root"][m]["evals_std"] for m in methods], capsize=4,
           color=[colors[m] for m in methods], alpha=0.88)
    ax.set_ylabel("Total Scalar Evals (f, f', f'')")
    ax.set_title("Simple Roots: Total Scalar Evals")
    ax.grid(True, axis="y", alpha=0.3)

    ax = axes[2]
    ax.bar(methods, [summary["multiple_root_m3"][m]["iters_mean"] for m in methods],
           yerr=[summary["multiple_root_m3"][m]["iters_std"] for m in methods], capsize=4,
           color=[colors[m] for m in methods], alpha=0.88)
    ax.set_ylabel("Mean Iterations (m=3 Root)")
    ax.set_title("Multiple Root (m=3): Linear Degradation")
    ax.grid(True, axis="y", alpha=0.3)

    fig.suptitle("Root-Finding Convergence Benchmark: Halley vs Newton, Secant & Bisection (12 seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)

    print(f"P12_DONE verdict={verdict}")
    for m in methods:
        sr = summary["simple_root"][m]
        mr = summary["multiple_root_m3"][m]
        print(f"  {m:10s} simple: it={sr['iters_mean']:.2f}, ev={sr['evals_mean']:.2f} | mult(m=3): it={mr['iters_mean']:.2f}, ev={mr['evals_mean']:.2f}")
    print(f"  t_iter(H vs N)={t_iter_h_vs_n['t_stat']:.2f}, t_eval(H vs S)={t_eval_h_vs_s['t_stat']:.2f}, t_mult(H vs N)={t_mult_h_vs_n['t_stat']:.2f}")


if __name__ == "__main__":
    run()
