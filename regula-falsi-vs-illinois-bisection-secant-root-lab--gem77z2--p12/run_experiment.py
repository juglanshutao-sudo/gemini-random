#!/usr/bin/env python3
"""P12: Regula Falsi vs Illinois vs Bisection vs Secant Root-Finding Lab (Batch 77)."""
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7701, 7713))
T_CRIT = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}

TOL = 1e-10
MAX_EVAL = 600

def make_problem(family, seed):
    rng = random.Random(seed)
    if family == "Mild Cubic":
        c = rng.uniform(1.5, 4.0)
        return (lambda x: x**3 + 0.5*x - c), 0.0, 2.5
    elif family == "Steep Exp":
        k = rng.uniform(4.5, 6.5)
        c = rng.uniform(8.0, 25.0)
        return (lambda x: math.exp(k * x) - c), 0.0, 1.5
    else:
        c = rng.uniform(0.05, 0.35)
        return (lambda x: x**11 - c), 0.0, 1.5

def bisection(f, a, b):
    fa, fb = f(a), f(b)
    evals = 2
    while evals < MAX_EVAL:
        m = 0.5 * (a + b)
        fm = f(m); evals += 1
        if abs(fm) <= TOL or abs(b - a) <= 1e-12:
            return m, evals, True
        if fa * fm <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return 0.5 * (a + b), evals, False

def regula_falsi(f, a, b):
    fa, fb = f(a), f(b)
    evals = 2
    c = a
    while evals < MAX_EVAL:
        if abs(fb - fa) < 1e-15: break
        c = b - fb * (b - a) / (fb - fa)
        fc = f(c); evals += 1
        if abs(fc) <= TOL or abs(b - a) <= 1e-12:
            return c, evals, True
        if fa * fc <= 0:
            b, fb = c, fc
        else:
            a, fa = c, fc
    return c, evals, False

def illinois(f, a, b):
    fa, fb = f(a), f(b)
    evals = 2
    side = 0
    c = a
    while evals < MAX_EVAL:
        if abs(fb - fa) < 1e-15: break
        c = (a * fb - b * fa) / (fb - fa)
        fc = f(c); evals += 1
        if abs(fc) <= TOL or abs(b - a) <= 1e-12:
            return c, evals, True
        if fa * fc <= 0:
            b, fb = c, fc
            if side == -1:
                fa *= 0.5
            side = -1
        else:
            a, fa = c, fc
            if side == 1:
                fb *= 0.5
            side = 1
    return c, evals, False

def secant(f, a, b):
    x0, x1 = a, b
    f0, f1 = f(x0), f(x1)
    evals = 2
    while evals < MAX_EVAL:
        if abs(f1 - f0) < 1e-15:
            return x1, evals, False
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        if not math.isfinite(x2) or abs(x2) > 50.0:
            return x2, evals, False
        f2 = f(x2); evals += 1
        if abs(f2) <= TOL:
            return x2, evals, (a <= x2 <= b)
        x0, f0, x1, f1 = x1, f1, x2, f2
    return x1, evals, False

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        t = 0.0 if abs(m) <= 1e-18 else (1e9 if m > 0 else -1e9)
    else:
        t = m / math.sqrt(var / len(d))
    return m, t, abs(t) > T_CRIT

def main():
    fams = ["Mild Cubic", "Steep Exp", "High-Power x^11"]
    summary = {}
    for fam in fams:
        e_bis, e_rf, e_ill, e_sec = [], [], [], []
        ok_rf, ok_ill, ok_sec = 0, 0, 0
        for s in SEEDS:
            f, a, b = make_problem(fam, s)
            rb, eb, ob = bisection(f, a, b)
            rr, er, orf = regula_falsi(f, a, b)
            ri, ei, oill = illinois(f, a, b)
            rs, es, osec = secant(f, a, b)
            assert ob and oill and abs(rb - ri) < 1e-8, (fam, s, rb, ri)
            e_bis.append(eb); e_rf.append(er); e_ill.append(ei); e_sec.append(es)
            ok_rf += int(orf); ok_ill += int(oill); ok_sec += int(osec)
        d_ir, t_ir, sig_ir = paired_t(e_ill, e_rf)
        d_ib, t_ib, sig_ib = paired_t(e_ill, e_bis)
        summary[fam] = {
            "bisection_evals": float(np.mean(e_bis)),
            "regula_falsi_evals": float(np.mean(e_rf)),
            "illinois_evals": float(np.mean(e_ill)),
            "secant_evals": float(np.mean(e_sec)),
            "rf_conv_rate": ok_rf / len(SEEDS),
            "illinois_conv_rate": ok_ill / len(SEEDS),
            "secant_inbracket_conv_rate": ok_sec / len(SEEDS),
            "t_ill_vs_rf": float(t_ir), "sig_ill_vs_rf": bool(sig_ir),
            "t_ill_vs_bis": float(t_ib), "sig_ill_vs_bis": bool(sig_ib),
        }

    all_beat_rf = all(summary[f]["illinois_evals"] < summary[f]["regula_falsi_evals"] and summary[f]["sig_ill_vs_rf"] for f in fams)
    all_beat_bis = all(summary[f]["illinois_evals"] < summary[f]["bisection_evals"] and summary[f]["sig_ill_vs_bis"] for f in fams)
    verdict = "成立" if (all_beat_rf and all_beat_bis) else ("部分成立" if (all_beat_rf or all_beat_bis) else "已否证")

    out = {"project": "P12-regula-falsi-vs-illinois-bisection-secant", "seeds": len(SEEDS), "verdict": verdict, "families": summary}
    Path("regula-falsi-vs-illinois-bisection-secant-root-lab--gem77z2--p12/results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=150)
    x = np.arange(len(fams))
    w = 0.20
    rf_vals = [summary[f]["regula_falsi_evals"] for f in fams]
    bis_vals = [summary[f]["bisection_evals"] for f in fams]
    ill_vals = [summary[f]["illinois_evals"] for f in fams]
    sec_vals = [summary[f]["secant_evals"] for f in fams]
    axes[0].bar(x - 1.5*w, rf_vals, w, label="Regula Falsi", color="#dc2626")
    axes[0].bar(x - 0.5*w, bis_vals, w, label="Bisection", color="#64748b")
    axes[0].bar(x + 0.5*w, ill_vals, w, label="Illinois", color="#2563eb")
    sec_bars = axes[0].bar(x + 1.5*w, sec_vals, w, label="Secant", color="#16a34a")
    for idx, f in enumerate(fams):
        if summary[f]["secant_inbracket_conv_rate"] == 0.0:
            sec_bars[idx].set_facecolor("#cbd5e1")
            sec_bars[idx].set_edgecolor("#dc2626")
            sec_bars[idx].set_hatch("//")
            axes[0].text(x[idx] + 1.5*w, sec_vals[idx] * 1.25, "DIVERGED\n(0/12)", ha="center", va="bottom", fontsize=6.5, color="#dc2626", fontweight="bold")
        if summary[f]["rf_conv_rate"] == 0.0:
            axes[0].text(x[idx] - 1.5*w, rf_vals[idx] * 1.08, "cap", ha="center", va="bottom", fontsize=6.8, color="#dc2626", fontweight="bold")
    axes[0].set_yscale("log")
    axes[0].set_ylim(2, 1400)
    axes[0].set_xticks(x); axes[0].set_xticklabels(fams, fontsize=8.5)
    axes[0].set_ylabel("Function Evaluations (log scale)")
    axes[0].set_title("Mean Evaluations to tol=1e-10")
    axes[0].legend(fontsize=7.5, loc="upper left"); axes[0].grid(axis="y", alpha=0.3)

    axes[1].bar(x - 0.25, [summary[f]["rf_conv_rate"]*100 for f in fams], 0.25, label="Regula Falsi", color="#dc2626")
    axes[1].bar(x,        [summary[f]["illinois_conv_rate"]*100 for f in fams], 0.25, label="Illinois", color="#2563eb")
    axes[1].bar(x + 0.25, [summary[f]["secant_inbracket_conv_rate"]*100 for f in fams], 0.25, label="Secant (in-bracket)", color="#16a34a")
    axes[1].set_ylim(0, 128); axes[1].set_xticks(x); axes[1].set_xticklabels(fams, fontsize=8.5)
    axes[1].set_ylabel("Convergence Rate (%)"); axes[1].set_title("Reliability Within 600 Evals")
    axes[1].legend(fontsize=7.5, loc="upper right", ncol=2); axes[1].grid(axis="y", alpha=0.3)

    speedup_rf = [summary[f]["regula_falsi_evals"] / summary[f]["illinois_evals"] for f in fams]
    speedup_bis = [summary[f]["bisection_evals"] / summary[f]["illinois_evals"] for f in fams]
    axes[2].bar(x - 0.18, speedup_rf, 0.35, label="vs Regula Falsi", color="#dc2626")
    axes[2].bar(x + 0.18, speedup_bis, 0.35, label="vs Bisection", color="#2563eb")
    axes[2].axhline(1.0, color="#334155", ls="--", lw=1)
    axes[2].set_xticks(x); axes[2].set_xticklabels(fams, fontsize=8.5)
    axes[2].set_ylabel("Eval Reduction Factor (x)"); axes[2].set_title("Illinois Reduction Factor")
    axes[2].legend(fontsize=8); axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P12 Root-Finding Benchmark: Illinois Eliminates Regula Falsi Stagnation | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig("regula-falsi-vs-illinois-bisection-secant-root-lab--gem77z2--p12/benchmark_plot.png")
    print(f"P12 DONE | verdict={verdict} | x^11: RF={summary['High-Power x^11']['regula_falsi_evals']:.1f} Bis={summary['High-Power x^11']['bisection_evals']:.1f} Ill={summary['High-Power x^11']['illinois_evals']:.1f}")

if __name__ == "__main__":
    main()
