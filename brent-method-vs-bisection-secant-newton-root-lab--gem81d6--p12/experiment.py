#!/usr/bin/env python3
"""Exploratory R&D Lab: Brent's Method vs Bisection, Secant & Newton-Raphson Root-Finding."""
from __future__ import annotations
import json, math, random
from pathlib import Path
from typing import Callable, Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8121, 8133))  # 12 seeds
T_CRIT_DF11 = 2.201
TOL = 1e-11
MAX_ITER = 120

def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

def mean_std(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / max(1, len(vals) - 1)
    return m, math.sqrt(v)

# --- 4 Root Finders (return: converged, evals, root) ---
def solve_bisection(f: Callable[[float], float], a: float, b: float) -> Tuple[bool, int, float]:
    fa, fb = f(a), f(b)
    evals = 2
    if fa * fb > 0:
        return False, evals, float("nan")
    for _ in range(MAX_ITER):
        m = 0.5 * (a + b)
        fm = f(m); evals += 1
        if abs(fm) < TOL or 0.5 * abs(b - a) < TOL:
            return True, evals, m
        if fa * fm <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return False, evals, 0.5 * (a + b)

def solve_brent(f: Callable[[float], float], a: float, b: float) -> Tuple[bool, int, float]:
    fa, fb = f(a), f(b)
    evals = 2
    if fa * fb > 0:
        return False, evals, float("nan")
    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa
    c, fc = a, fa
    d = e = b - a
    for _ in range(MAX_ITER):
        if abs(fb) < TOL or abs(b - a) < TOL:
            return True, evals, b
        if fa != fc and fb != fc:
            s = (a * fb * fc / ((fa - fb) * (fa - fc))
                 + b * fa * fc / ((fb - fa) * (fb - fc))
                 + c * fa * fb / ((fc - fa) * (fc - fb)))
        else:
            s = b - fb * (b - a) / (fb - fa)
        cond1 = not ((3 * a + b) / 4 <= s <= b or b <= s <= (3 * a + b) / 4)
        cond2 = abs(s - b) >= 0.5 * abs(b - c)
        cond3 = abs(b - c) < TOL
        if cond1 or cond2 or cond3:
            s = 0.5 * (a + b)
        fs = f(s); evals += 1
        c, fc = b, fb
        if fa * fs <= 0:
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a
            fa, fb = fb, fa
    return False, evals, b

def solve_secant(f: Callable[[float], float], a: float, b: float) -> Tuple[bool, int, float]:
    x0, x1 = a, b
    f0, f1 = f(x0), f(x1)
    evals = 2
    for _ in range(MAX_ITER):
        if abs(f1) < TOL:
            return True, evals, x1
        denom = f1 - f0
        if abs(denom) < 1e-15:
            return False, evals, x1
        x2 = x1 - f1 * (x1 - x0) / denom
        if not math.isfinite(x2) or abs(x2) > 1e6:
            return False, evals, float("nan")
        f2 = f(x2); evals += 1
        x0, f0, x1, f1 = x1, f1, x2, f2
    return abs(f1) < TOL, evals, x1

def solve_newton(f: Callable[[float], float], df: Callable[[float], float], x0: float) -> Tuple[bool, int, float]:
    x = x0
    evals = 0
    for _ in range(MAX_ITER):
        fx = f(x); evals += 1
        if abs(fx) < TOL:
            return True, evals, x
        dfx = df(x); evals += 1
        if abs(dfx) < 1e-14:
            return False, evals, x
        x_next = x - fx / dfx
        if not math.isfinite(x_next) or abs(x_next) > 1e6:
            return False, evals, float("nan")
        x = x_next
    return False, evals, x

def build_problem(regime: str, seed: int):
    rng = random.Random(seed)
    r = rng.uniform(-0.35, 0.35)
    if regime == "A_smooth_convex":
        k = rng.uniform(0.9, 1.4)
        f = lambda x: math.exp(k * (x - r)) - 1.0
        df = lambda x: k * math.exp(k * (x - r))
        a, b = r - rng.uniform(0.9, 2.1), r + rng.uniform(0.8, 1.9)
        x0 = a + 0.15 * (b - a)
    elif regime == "B_flat_inflection":
        eps = rng.uniform(1e-4, 4e-4)
        f = lambda x: (x - r) ** 3 + eps * (x - r)
        df = lambda x: 3.0 * (x - r) ** 2 + eps
        a, b = r - rng.uniform(0.9, 1.8), r + rng.uniform(1.1, 2.1)
        x0 = b - 0.1
    else:  # C_steep_nonconvex: arctan / tanh sigmoid with huge flat tails
        s = rng.uniform(7.5, 10.0)
        f = lambda x: math.tanh(s * (x - r)) + 0.02 * (x - r)
        df = lambda x: s / (math.cosh(min(30.0, abs(s * (x - r)))) ** 2) + 0.02
        a, b = r - rng.uniform(1.4, 2.2), r + rng.uniform(1.8, 2.7)
        x0 = b - 0.15
    return f, df, a, b, x0, r

def main() -> None:
    regimes = ["A_smooth_convex", "B_flat_inflection", "C_steep_nonconvex"]
    methods = ["brent", "bisection", "secant", "newton"]
    evals_map = {r: {m: [] for m in methods} for r in regimes}
    conv_map = {r: {m: 0 for m in methods} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            f, df, a, b, x0, true_r = build_problem(r, s)
            for m in methods:
                if m == "brent":
                    ok, ev, root = solve_brent(f, a, b)
                elif m == "bisection":
                    ok, ev, root = solve_bisection(f, a, b)
                elif m == "secant":
                    ok, ev, root = solve_secant(f, a, b)
                else:
                    ok, ev, root = solve_newton(f, df, x0)
                if ok:
                    assert abs(f(root)) < 1e-8 and abs(root - true_r) < 1e-4, f"{r}/{m} bad root"
                    conv_map[r][m] += 1
                    evals_map[r][m].append(float(ev))
                else:
                    # Penalize non-convergence at MAX_ITER cap for statistical comparison
                    evals_map[r][m].append(float(MAX_ITER))

    summary = {}
    ttests = {}
    for r in regimes:
        summary[r] = {}
        ttests[r] = {}
        for m in methods:
            mu, sd = mean_std(evals_map[r][m])
            summary[r][m] = {
                "mean_evals": round(mu, 2),
                "std_evals": round(sd, 2),
                "convergence_rate": round(conv_map[r][m] / len(SEEDS), 3),
            }
        for b in ["bisection", "secant", "newton"]:
            ttests[r][f"brent_vs_{b}"] = paired_t_df11(evals_map[r]["brent"], evals_map[r][b])

    brent_100 = all(summary[r]["brent"]["convergence_rate"] == 1.0 for r in regimes)
    beats_bisect_all = all(
        ttests[r]["brent_vs_bisection"]["significant"] and ttests[r]["brent_vs_bisection"]["mean_diff"] < 0
        for r in regimes
    )
    unbracketed_fails_c = (
        summary["C_steep_nonconvex"]["secant"]["convergence_rate"] < 1.0
        or summary["C_steep_nonconvex"]["newton"]["convergence_rate"] < 1.0
    )
    verdict = "成立" if (brent_100 and beats_bisect_all and unbracketed_fails_c) else "有条件成立"

    results = {
        "project": "brent-method-vs-bisection-secant-newton-root-lab--gem81d6--p12",
        "seeds": SEEDS,
        "summary": summary,
        "paired_t_tests_df11": ttests,
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.7), dpi=150)
    titles = [
        "Regime A: Smooth Convex (exp)",
        "Regime B: Flat Inflection (x^3 + eps*x)",
        "Regime C: Steep Non-Convex (tanh)",
    ]
    labels = ["Brent", "Bisection", "Secant", "Newton"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    for ax, r, title in zip(axes, regimes, titles):
        means = [summary[r][m]["mean_evals"] for m in methods]
        stds = [summary[r][m]["std_evals"] for m in methods]
        crates = [summary[r][m]["convergence_rate"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        top = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top * 1.28)
        for bar, mu, sd, cr in zip(bars, means, stds, crates):
            tag = f"{mu:.1f}\n({int(round(cr*100))}%)"
            ax.text(bar.get_x() + bar.get_width() / 2, mu + sd + top * 0.03,
                    tag, ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_ylabel("Function Evals (cap=120 on fail)", fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
    fig.suptitle(f"Root-Finding Solvers (12 Seeds, Paired t df=11) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P12_DONE verdict={VERDICT_EN[verdict]} C={summary['C_steep_nonconvex']}")

if __name__ == "__main__":
    main()
