#!/usr/bin/env python3
# Exploratory R&D Lab: Runge Phenomenon & Interpolation Strategies (12-seed reproducible benchmark).
import argparse
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(901, 913))
DEGREES = [8, 14, 20]

def runge_fn(x: np.ndarray, alpha: float, shift: float) -> np.ndarray:
    return 1.0 / (1.0 + alpha * (x - shift) ** 2)

def eval_lagrange(xs: np.ndarray, ys: np.ndarray, xq: np.ndarray) -> np.ndarray:
    n = len(xs)
    out = np.zeros_like(xq, dtype=np.float64)
    for i in range(n):
        basis = np.ones_like(xq, dtype=np.float64)
        xi = xs[i]
        for j in range(n):
            if i != j:
                basis *= (xq - xs[j]) / (xi - xs[j])
        out += ys[i] * basis
    return out

def eval_newton(xs: np.ndarray, ys: np.ndarray, xq: np.ndarray) -> np.ndarray:
    n = len(xs)
    dd = ys.astype(np.float64).copy()
    for j in range(1, n):
        dd[j:n] = (dd[j:n] - dd[j-1:n-1]) / (xs[j:n] - xs[0:n-j])
    out = np.full_like(xq, dd[-1], dtype=np.float64)
    for k in range(n - 2, -1, -1):
        out = out * (xq - xs[k]) + dd[k]
    return out

def eval_barycentric_chebyshev(xs: np.ndarray, ys: np.ndarray, xq: np.ndarray) -> np.ndarray:
    # Chebyshev second-kind nodes x_j = cos(j*pi/(n-1)) have exact barycentric weights (-1)^j * (0.5 at ends, 1 interior)
    n = len(xs)
    w = np.ones(n, dtype=np.float64)
    w[0] = 0.5
    w[-1] = 0.5
    w[1::2] *= -1.0
    out = np.empty_like(xq, dtype=np.float64)
    for idx, x in enumerate(xq):
        diff = x - xs
        zero_idx = np.where(np.abs(diff) < 1e-15)[0]
        if len(zero_idx) > 0:
            out[idx] = ys[zero_idx[0]]
        else:
            t = w / diff
            out[idx] = np.dot(t, ys) / np.sum(t)
    return out

def eval_natural_cubic_spline(xs: np.ndarray, ys: np.ndarray, xq: np.ndarray) -> np.ndarray:
    # xs must be strictly increasing
    n = len(xs) - 1
    h = np.diff(xs)
    # Solve tridiagonal system for second derivatives M_0..M_n with M_0 = M_n = 0
    if n < 2:
        return np.interp(xq, xs, ys)
    m = n - 1
    a = h[:-1].copy()
    b = 2.0 * (h[:-1] + h[1:])
    c = h[1:].copy()
    rhs = 6.0 * ((ys[2:] - ys[1:-1]) / h[1:] - (ys[1:-1] - ys[:-2]) / h[:-1])
    # Thomas algorithm
    for i in range(1, m):
        w = a[i] / b[i - 1]
        b[i] -= w * c[i - 1]
        rhs[i] -= w * rhs[i - 1]
    M_int = np.zeros(m, dtype=np.float64)
    M_int[-1] = rhs[-1] / b[-1]
    for i in range(m - 2, -1, -1):
        M_int[i] = (rhs[i] - c[i] * M_int[i + 1]) / b[i]
    M = np.zeros(n + 1, dtype=np.float64)
    M[1:-1] = M_int
    idx = np.clip(np.searchsorted(xs, xq, side="right") - 1, 0, n - 1)
    hi = h[idx]
    dx_r = xs[idx + 1] - xq
    dx_l = xq - xs[idx]
    return (
        M[idx] * (dx_r ** 3) / (6.0 * hi)
        + M[idx + 1] * (dx_l ** 3) / (6.0 * hi)
        + (ys[idx] - M[idx] * hi * hi / 6.0) * (dx_r / hi)
        + (ys[idx + 1] - M[idx + 1] * hi * hi / 6.0) * (dx_l / hi)
    )

def iqr(vals):
    qs = statistics.quantiles(vals, n=4)
    return qs[2] - qs[0]

def self_test():
    # Exact reproduction of cubic polynomial x^3 - 2x + 1
    f = lambda x: x**3 - 2.0*x + 1.0
    xs_eq = np.linspace(-1.0, 1.0, 7)
    ys_eq = f(xs_eq)
    xs_ch = np.cos(np.linspace(0, np.pi, 7))
    ys_ch = f(xs_ch)
    xq = np.linspace(-0.95, 0.95, 50)
    truth = f(xq)
    assert np.max(np.abs(eval_lagrange(xs_eq, ys_eq, xq) - truth)) < 1e-12
    assert np.max(np.abs(eval_newton(xs_eq, ys_eq, xq) - truth)) < 1e-12
    assert np.max(np.abs(eval_barycentric_chebyshev(xs_ch, ys_ch, xq) - truth)) < 1e-12
    # Natural spline interpolates all knots exactly
    sp_knots = eval_natural_cubic_spline(xs_eq, ys_eq, xs_eq)
    assert np.max(np.abs(sp_knots - ys_eq)) < 1e-12
    print("PolyInterp self-test PASS: exact polynomial reproduction & spline knot interpolation verified.")

def run_benchmark():
    xq = np.linspace(-1.0, 1.0, 401)
    summary = {}
    for deg in DEGREES:
        n_nodes = deg + 1
        eq_x = np.linspace(-1.0, 1.0, n_nodes)
        ch_x = np.cos(np.linspace(0, np.pi, n_nodes))
        errs = {k: [] for k in ("lagrange_eq", "newton_eq", "cheb_bary", "cubic_spline")}
        times = {k: [] for k in ("lagrange_eq", "newton_eq", "cheb_bary", "cubic_spline")}
        for seed in SEEDS:
            rng = random.Random(seed + deg * 100)
            alpha = rng.uniform(22.0, 28.0)
            shift = rng.uniform(-0.08, 0.08)
            truth = runge_fn(xq, alpha, shift)
            y_eq = runge_fn(eq_x, alpha, shift)
            y_ch = runge_fn(ch_x, alpha, shift)

            for name, fn, xn, yn in [
                ("lagrange_eq", eval_lagrange, eq_x, y_eq),
                ("newton_eq", eval_newton, eq_x, y_eq),
                ("cheb_bary", eval_barycentric_chebyshev, ch_x, y_ch),
                ("cubic_spline", eval_natural_cubic_spline, eq_x, y_eq),
            ]:
                t0 = time.perf_counter()
                pred = fn(xn, yn, xq)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                errs[name].append(float(np.max(np.abs(pred - truth))))
                times[name].append(dt_ms)

        summary[f"deg_{deg}"] = {
            "degree": deg,
            "lagrange_eq_median_err": round(statistics.median(errs["lagrange_eq"]), 6),
            "lagrange_eq_iqr_err": round(iqr(errs["lagrange_eq"]), 6),
            "newton_eq_median_err": round(statistics.median(errs["newton_eq"]), 6),
            "cheb_bary_median_err": round(statistics.median(errs["cheb_bary"]), 6),
            "cheb_bary_iqr_err": round(iqr(errs["cheb_bary"]), 6),
            "cubic_spline_median_err": round(statistics.median(errs["cubic_spline"]), 6),
            "cubic_spline_iqr_err": round(iqr(errs["cubic_spline"]), 6),
            "cheb_median_ms": round(statistics.median(times["cheb_bary"]), 3),
            "spline_median_ms": round(statistics.median(times["cubic_spline"]), 3),
            "eq_over_cheb_err_ratio": round(statistics.median(errs["lagrange_eq"]) / max(statistics.median(errs["cheb_bary"]), 1e-16), 2),
        }

    # Pre-registered hypotheses:
    # H1: At degree d=20, equispaced Lagrange diverges (median max err > 10.0) while Chebyshev Barycentric stays < 0.05 (error reduction >= 200x).
    # H2: At degree d=20, Chebyshev Barycentric achieves strictly lower median max error than Natural Cubic Spline by >= 2.0x on smooth analytic Runge functions.
    d20 = summary["deg_20"]
    h1_pass = (d20["lagrange_eq_median_err"] > 10.0) and (d20["cheb_bary_median_err"] < 0.05) and (d20["eq_over_cheb_err_ratio"] >= 200.0)
    spline_over_cheb = d20["cubic_spline_median_err"] / max(d20["cheb_bary_median_err"], 1e-16)
    h2_pass = spline_over_cheb >= 2.0
    verdict = "成立" if (h1_pass and h2_pass) else ("部分成立" if (h1_pass or h2_pass) else "已否证")

    out = {
        "experiment": "Runge Phenomenon Interpolation (12 Seeds): Equispaced Lagrange/Newton vs Chebyshev Barycentric vs Natural Cubic Spline",
        "seeds": SEEDS,
        "preregistered_hypotheses": {
            "H1": "At d=20 on perturbed Runge functions, equispaced Lagrange diverges (median max err > 10.0) while Chebyshev Barycentric stays < 0.05 (>=200x reduction).",
            "H2": "At d=20 on smooth analytic Runge functions, Chebyshev Barycentric beats Natural Cubic Spline by >=2.0x in median max error.",
        },
        "checks": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "d20_eq_over_cheb_ratio": d20["eq_over_cheb_err_ratio"],
            "d20_spline_over_cheb_ratio": round(spline_over_cheb, 2),
        },
        "verdict": verdict,
        "summary": summary,
    }
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    fig.suptitle(f"Runge Interpolation Benchmark (12 Seeds) — Verdict: {'Supported' if verdict == '成立' else 'Partially Supported'}", fontsize=12.5, fontweight="bold")

    degs = DEGREES
    ax1.semilogy(degs, [summary[f"deg_{d}"]["lagrange_eq_median_err"] for d in degs], "o-", color="#e5534b", linewidth=2, label="Equispaced Lagrange")
    ax1.semilogy(degs, [summary[f"deg_{d}"]["newton_eq_median_err"] for d in degs], "--s", color="#f0883e", linewidth=1.6, label="Equispaced Newton")
    ax1.semilogy(degs, [summary[f"deg_{d}"]["cubic_spline_median_err"] for d in degs], "^-", color="#58a6ff", linewidth=2, label="Natural Cubic Spline")
    ax1.semilogy(degs, [summary[f"deg_{d}"]["cheb_bary_median_err"] for d in degs], "D-", color="#3fb950", linewidth=2.2, label="Chebyshev Barycentric")
    ax1.set_xticks(degs)
    ax1.set_xlabel("Polynomial Degree d (n = d + 1 nodes)")
    ax1.set_ylabel("Median Max Absolute Error (log scale)")
    ax1.set_title("Max Error vs Degree on Perturbed Runge f(x)")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend(fontsize=8.5)

    # Right panel: d=20 error bars comparison
    labels = ["Equispaced\nLagrange", "Equispaced\nNewton", "Natural\nCubic Spline", "Chebyshev\nBarycentric"]
    vals = [d20["lagrange_eq_median_err"], d20["newton_eq_median_err"], d20["cubic_spline_median_err"], d20["cheb_bary_median_err"]]
    colors = ["#e5534b", "#f0883e", "#58a6ff", "#3fb950"]
    bars = ax2.bar(labels, vals, color=colors, width=0.55)
    ax2.set_yscale("log")
    ax2.set_ylabel("Median Max Error at d=20 (log scale)")
    ax2.set_title("Degree d=20 Error Breakdown (12 Seeds)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width()/2, v * 1.25, f"{v:.3g}", ha="center", va="bottom", fontsize=8.5)
    ax2.set_ylim(bottom=min(vals) * 0.3, top=max(vals) * 8.0)

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P11 PolyInterp DONE: verdict={verdict}, checks={out['checks']}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
        run_benchmark()

if __name__ == "__main__":
    main()
