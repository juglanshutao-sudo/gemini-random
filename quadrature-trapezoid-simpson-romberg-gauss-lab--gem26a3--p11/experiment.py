#!/usr/bin/env python3
"""
Exploratory Lab P11: Numerical Quadrature at Matched Function-Evaluation Budget (N_eval = 17).
Compares Composite Trapezoid, Composite Simpson, Romberg (R_{4,4}), and 17-point Gauss-Legendre
across 12 fixed seeds on (1) Smooth Analytic integrands and (2) Nonsmooth C^1 Cusp integrands on [-1, 1].
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import sys
from pathlib import Path
from typing import Callable, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [1103 + i * 19 for i in range(12)]
N_EVAL = 17  # 16 subintervals => 17 function evaluations for Trapezoid, Simpson, Romberg, and GL-17


def quad_trapezoid(f: Callable[[np.ndarray], np.ndarray], a: float = -1.0, b: float = 1.0, n_pts: int = N_EVAL) -> float:
    x = np.linspace(a, b, n_pts)
    y = f(x)
    h = (b - a) / (n_pts - 1)
    return float(h * (0.5 * y[0] + np.sum(y[1:-1]) + 0.5 * y[-1]))


def quad_simpson(f: Callable[[np.ndarray], np.ndarray], a: float = -1.0, b: float = 1.0, n_pts: int = N_EVAL) -> float:
    assert n_pts % 2 == 1
    x = np.linspace(a, b, n_pts)
    y = f(x)
    h = (b - a) / (n_pts - 1)
    return float((h / 3.0) * (y[0] + y[-1] + 4.0 * np.sum(y[1:-1:2]) + 2.0 * np.sum(y[2:-2:2])))


def quad_romberg(f: Callable[[np.ndarray], np.ndarray], a: float = -1.0, b: float = 1.0, levels: int = 5) -> float:
    # 5 levels => 2^4 = 16 intervals => 17 unique function evaluations
    x_full = np.linspace(a, b, (1 << (levels - 1)) + 1)
    y_full = f(x_full)
    R = np.zeros((levels, levels), dtype=np.float64)
    for k in range(levels):
        stride = 1 << (levels - 1 - k)
        yk = y_full[::stride]
        h = (b - a) / (len(yk) - 1)
        R[k, 0] = h * (0.5 * yk[0] + np.sum(yk[1:-1]) + 0.5 * yk[-1])
        for j in range(1, k + 1):
            R[k, j] = R[k, j - 1] + (R[k, j - 1] - R[k - 1, j - 1]) / (4**j - 1)
    return float(R[levels - 1, levels - 1])


GL_NODES, GL_WEIGHTS = np.polynomial.legendre.leggauss(N_EVAL)


def quad_gauss(f: Callable[[np.ndarray], np.ndarray], a: float = -1.0, b: float = 1.0) -> float:
    mid = 0.5 * (a + b)
    half = 0.5 * (b - a)
    return float(half * np.sum(GL_WEIGHTS * f(mid + half * GL_NODES)))


def make_smooth_case(seed: int):
    rng = np.random.default_rng(seed)
    c = float(rng.uniform(1.5, 4.0))
    s = float(rng.uniform(-0.35, 0.35))
    w = float(rng.uniform(1.5, 3.2))
    # Exact integral of 1/(1 + c*(x-s)^2) + cos(w*x) on [-1, 1]
    sc = math.sqrt(c)
    exact = (math.atan(sc * (1.0 - s)) - math.atan(sc * (-1.0 - s))) / sc + 2.0 * math.sin(w) / w
    fn = lambda x: 1.0 / (1.0 + c * (x - s) ** 2) + np.cos(w * x)
    return fn, exact


def make_cusp_case(seed: int):
    rng = np.random.default_rng(seed)
    c0 = float(rng.uniform(-0.45, 0.45))
    w = float(rng.uniform(1.2, 2.8))
    # Exact integral of |x - c0|^1.5 + 0.5*cos(w*x) on [-1, 1]
    exact = 0.4 * ((1.0 - c0) ** 2.5 + (1.0 + c0) ** 2.5) + math.sin(w) / w
    fn = lambda x: np.abs(x - c0) ** 1.5 + 0.5 * np.cos(w * x)
    return fn, exact


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    methods = {
        "Trapezoid": quad_trapezoid,
        "Simpson": quad_simpson,
        "Romberg": quad_romberg,
        "Gauss-17": quad_gauss,
    }
    gc.collect()
    errs = {"smooth": {m: [] for m in methods}, "cusp": {m: [] for m in methods}}

    for s in SEEDS:
        for wname, maker in (("smooth", make_smooth_case), ("cusp", make_cusp_case)):
            fn, exact = maker(s)
            for mname, mfn in methods.items():
                est = mfn(fn)
                errs[wname][mname].append(max(abs(est - exact), 1e-16))

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for wname in ("smooth", "cusp"):
        summary[wname] = {}
        for mname in methods:
            arr = np.array(errs[wname][mname], dtype=np.float64)
            summary[wname][mname] = {
                "mae": float(arr.mean()),
                "median_err": float(np.median(arr)),
                "log10_mae": round(float(np.log10(arr.mean())), 3),
            }

    gl_s = summary["smooth"]["Gauss-17"]["mae"]
    simp_s = summary["smooth"]["Simpson"]["mae"]
    romb_s = summary["smooth"]["Romberg"]["mae"]
    gl_c = summary["cusp"]["Gauss-17"]["mae"]
    simp_c = summary["cusp"]["Simpson"]["mae"]

    h1_smooth_vs_simp = (simp_s / gl_s) >= 100.0
    h2_smooth_vs_romb = (romb_s / gl_s) >= 10.0
    h3_cusp_vs_simp = (simp_c / gl_c) >= 10.0

    checks = {
        "H1_gl_100x_better_than_simpson_smooth": h1_smooth_vs_simp,
        "H2_gl_10x_better_than_romberg_smooth": h2_smooth_vs_romb,
        "H3_gl_10x_better_than_simpson_cusp": h3_cusp_vs_simp,
        "smooth_simpson_to_gl_ratio": round(simp_s / gl_s, 2),
        "smooth_romberg_to_gl_ratio": round(romb_s / gl_s, 2),
        "cusp_simpson_to_gl_ratio": round(simp_c / gl_c, 2),
    }

    if h1_smooth_vs_simp and h2_smooth_vs_romb and h3_cusp_vs_simp:
        verdict, verdict_en = "成立", "Supported"
    elif h1_smooth_vs_simp or h2_smooth_vs_romb or h3_cusp_vs_simp:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    results = {
        "experiment": "Numerical Quadrature at Matched Budget (N_eval=17): Trapezoid vs Simpson vs Romberg vs Gauss-Legendre",
        "seeds": SEEDS,
        "parameters": {"n_eval": N_EVAL, "interval": [-1.0, 1.0]},
        "hypothesis": "At N_eval=17, Gauss-Legendre achieves >=100x lower error than Simpson and >=10x lower error than Romberg on smooth analytic integrands, AND maintains >=10x lower error than Simpson on nonsmooth |x-c|^1.5 cusps.",
        "checks": checks,
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot (log10 MAE)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["Trapezoid", "Simpson", "Romberg", "Gauss-17"]
    colors = ["#ef4444", "#f59e0b", "#0284c7", "#059669"]

    for ax, (wkey, wtitle) in zip(axes, [("smooth", "Smooth Analytic Integrands"), ("cusp", "Nonsmooth |x - c|^1.5 Cusp Integrands")]):
        vals = [summary[wkey][n]["mae"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, vals, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=10, fontweight="bold")
        ax.set_ylabel("Mean Absolute Error (log scale)", fontsize=10)
        ax.set_title(wtitle, fontsize=11, fontweight="bold")
        ax.set_ylim(min(vals) * 0.25, max(vals) * 12.0)
        ax.grid(axis="y", which="both", linestyle="--", alpha=0.35)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v * 1.45, f"{v:.1e}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"Quadrature 12-Seed Benchmark (Matched N_eval={N_EVAL}) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    # Exactness test on polynomial x^4 on [-1, 1] => 2/5 = 0.4
    fn = lambda x: x ** 4
    assert abs(quad_gauss(fn) - 0.4) < 1e-14
    assert abs(quad_romberg(fn) - 0.4) < 1e-14
    assert abs(quad_simpson(fn) - 0.4) < 1e-4
    print("[PASS] P11 quadrature self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P11 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
