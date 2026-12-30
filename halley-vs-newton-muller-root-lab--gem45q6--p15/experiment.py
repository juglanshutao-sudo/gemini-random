#!/usr/bin/env python3
"""Exploratory Experiment P15 (V3): Halley vs Newton-Raphson, Muller, and Secant at Exact 6-Scalar-Eval Parity."""
import cmath
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4501, 4513))
EVAL_BUDGET = 6
T_CRIT = 2.201
FLOOR = 1e-14

def plot_two_panel(out_path, suptitle, panels, labels, keys, colors, ylabel, metric_key, std_key):
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.7), dpi=150)
    for ax, (s, title) in zip(axes, panels):
        means = [s[k][metric_key] for k in keys]
        stds = [s[k][std_key] for k in keys]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, edgecolor="#1e293b", alpha=0.92, error_kw={"elinewidth": 1.3})
        lo = min(m - sd for m, sd in zip(means, stds))
        hi = max(m + sd for m, sd in zip(means, stds))
        span = max(hi - lo, 1.0)
        pad = 0.05 * span
        ax.set_ylim(min(0.0, lo - 0.18 * span), max(0.0, hi + 0.18 * span))
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.tick_params(axis="x", labelsize=9)
        for bar, m, sd in zip(bars, means, stds):
            if m < 0:
                ax.text(bar.get_x() + bar.get_width()/2, m - sd - pad, f"{m:.2f}", ha="center", va="top", fontsize=8.5, fontweight="bold")
            else:
                ax.text(bar.get_x() + bar.get_width()/2, m + sd + pad, f"{m:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle(suptitle, fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def run_methods(f, df, d2f, x0, root):
    x = x0
    for _ in range(EVAL_BUDGET // 3):
        fx, dfx, d2fx = f(x), df(x), d2f(x)
        denom = 2.0 * dfx * dfx - fx * d2fx
        if abs(denom) < 1e-15:
            break
        x = x - (2.0 * fx * dfx) / denom
    err_halley = abs(x - root)

    x = x0
    for _ in range(EVAL_BUDGET // 2):
        fx, dfx = f(x), df(x)
        if abs(dfx) < 1e-15:
            break
        x = x - fx / dfx
    err_newton = abs(x - root)

    xa, xb = x0, x0 + 0.08
    fa, fb = f(xa), f(xb)
    for _ in range(EVAL_BUDGET - 2):
        if abs(fb - fa) < 1e-15:
            break
        xc = xb - fb * (xb - xa) / (fb - fa)
        xa, fa = xb, fb
        xb, fb = xc, f(xc)
    err_secant = abs(xb - root)

    p0, p1, p2 = complex(x0), complex(x0 + 0.04), complex(x0 + 0.08)
    f0, f1, f2 = f(p0), f(p1), f(p2)
    for _ in range(EVAL_BUDGET - 3):
        h1, h2 = p1 - p0, p2 - p1
        if abs(h1) < 1e-15 or abs(h2) < 1e-15 or abs(h1 + h2) < 1e-15:
            break
        d1 = (f1 - f0) / h1
        d2 = (f2 - f1) / h2
        d = (d2 - d1) / (h2 + h1)
        b = d2 + h2 * d
        disc = cmath.sqrt(b * b - 4.0 * f2 * d)
        E = b + disc if abs(b + disc) >= abs(b - disc) else b - disc
        if abs(E) < 1e-15:
            break
        p3 = p2 - 2.0 * f2 / E
        p0, f0, p1, f1, p2, f2 = p1, f1, p2, f2, p3, f(p3)
    err_muller = abs(p2 - root)

    out = {}
    for name, err in [("Halley_3rd", err_halley), ("Newton_2nd", err_newton), ("Muller_Quad", err_muller), ("Secant", err_secant)]:
        cens = err <= FLOOR
        out[name] = (math.log10(max(err, FLOOR)), cens)
    return out

def run_regime(regime):
    methods = ["Halley_3rd", "Newton_2nd", "Muller_Quad", "Secant"]
    per_seed = {m: [] for m in methods}
    cens = {m: 0 for m in methods}
    for sd in SEEDS:
        rng = np.random.default_rng(sd)
        r = float(rng.uniform(0.6, 1.8))
        if regime == "high_curvature_simple":
            k = float(rng.uniform(1.8, 2.8))
            delta = float(rng.uniform(0.45, 0.75))
            f = lambda x, k=k, r=r: cmath.exp(k * (x - r)) - 1.0 if isinstance(x, complex) else math.exp(k * (x - r)) - 1.0
            df = lambda x, k=k, r=r: k * math.exp(k * (x - r))
            d2f = lambda x, k=k, r=r: k * k * math.exp(k * (x - r))
            x0 = r + delta
        else:
            c = float(rng.uniform(1.5, 3.0))
            delta = float(rng.uniform(0.35, 0.55))
            f = lambda x, c=c, r=r: (x - r) ** 3 + c * (x - r)
            df = lambda x, c=c, r=r: 3.0 * (x - r) ** 2 + c
            d2f = lambda x, r=r: 6.0 * (x - r)
            x0 = r + delta
        res = run_methods(f, df, d2f, x0, r)
        for m in methods:
            v, c_flag = res[m]
            per_seed[m].append(round(v, 5))
            cens[m] += int(c_flag)
    summary = {}
    for m in methods:
        arr = np.array(per_seed[m])
        summary[m] = {
            "eval_budget": EVAL_BUDGET,
            "mean_log10_abs_err": round(float(arr.mean()), 4),
            "std_log10_abs_err": round(float(arr.std(ddof=1)), 4),
            "floor_censored_seeds": cens[m],
        }
    paired = {}
    h_arr = np.array(per_seed["Halley_3rd"])
    for b in methods[1:]:
        diff = h_arr - np.array(per_seed[b])
        md = float(diff.mean())
        sd_d = float(diff.std(ddof=1))
        t = md / (sd_d / math.sqrt(len(diff))) if sd_d > 0 else 0.0
        paired[b] = {"mean_diff": round(md, 5), "std_diff": round(sd_d, 5), "t_stat": round(t, 4)}
    return {"summary": summary, "paired_t_halley_minus_baseline": paired, "per_seed_log10_abs_err": per_seed}

def main():
    r1 = run_regime("high_curvature_simple")
    r2 = run_regime("odd_cubic_simple")
    w1 = sum(1 for v in r1["paired_t_halley_minus_baseline"].values() if v["t_stat"] < -T_CRIT)
    w2 = sum(1 for v in r2["paired_t_halley_minus_baseline"].values() if v["t_stat"] < -T_CRIT)
    verdict, verdict_zh = ("SUPPORTED", "成立") if (w1 == 3 and w2 == 3) else (("CONDITIONALLY SUPPORTED", "有条件成立") if (w1 == 3 and w2 < 3) else (("PARTIALLY SUPPORTED", "部分成立") if (w1 >= 1 or w2 >= 1) else ("REFUTED", "已否证")))
    out = {
        "experiment": "halley_vs_newton_muller_secant_6evals",
        "seeds": SEEDS,
        "eval_budget": EVAL_BUDGET,
        "efficiency_note": "Strictly counts each scalar eval of f, f', f'' as 1 unit with non-peeking stencils [x0, x0+0.08] / [x0, x0+0.04, x0+0.08]; on odd-cubic roots f''(r)=0 gives Newton accidental 3rd-order convergence (effective index 3^(1/2)=1.732 vs Halley 3^(1/3)=1.442).",
        "t_crit_df11": T_CRIT,
        "regimes": {"high_curvature_simple": r1, "odd_cubic_simple": r2},
        "wins": {"high_curvature_simple": w1, "odd_cubic_simple": w2},
        "verdict": verdict,
        "verdict_zh": verdict_zh,
        "verdict_reason": f"Under strict 6-scalar-eval parity, Halley wins {w1}/3 baselines on high-curvature exponential roots, but only {w2}/3 on odd-cubic roots where vanishing f''(r)=0 grants Newton accidental 3rd-order convergence while Halley pays for f'' evaluations.",
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plot_two_panel(
        Path(__file__).with_name("benchmark_plot.png"),
        f"P15: Halley vs Newton / Muller / Secant (12 Seeds, Verdict: {verdict})",
        [(r1["summary"], "High-Curvature Exp Root (6 Scalar Evals)"), (r2["summary"], "Odd Cubic Simple Root (6 Scalar Evals)")],
        ["Halley (2x3)", "Newton (3x2)", "Muller (3+3)", "Secant (2+4)"],
        ["Halley_3rd", "Newton_2nd", "Muller_Quad", "Secant"],
        ["#2563eb", "#0ea5e9", "#f59e0b", "#64748b"],
        "Mean log10(|x - r*|) [lower is better]", "mean_log10_abs_err", "std_log10_abs_err"
    )
    print(f"P15 V3 DONE | verdict={verdict_zh} | w1={w1}/3, w2={w2}/3 | cens={sum(v['floor_censored_seeds'] for r in out['regimes'].values() for v in r['summary'].values())}")

if __name__ == "__main__":
    main()
