#!/usr/bin/env python3
"""Batch 38 P11: 12-D Rosenbrock Optimization (L-BFGS vs Adam vs RMSProp vs Momentum-GD)."""
import argparse, json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3801, 3813))
T_CRIT = 2.201  # df=11, two-sided alpha=0.05

def rosen_val_grad(x):
    t1 = x[1:] - x[:-1]**2
    t2 = 1.0 - x[:-1]
    val = float(np.sum(100.0 * t1**2 + t2**2))
    g = np.zeros_like(x)
    g[:-1] += -400.0 * x[:-1] * t1 - 2.0 * t2
    g[1:] += 200.0 * t1
    return val, g

def opt_momentum(x0, budget=300, lr=1e-3, beta=0.9):
    x = x0.copy(); v = np.zeros_like(x)
    for _ in range(budget):
        _, g = rosen_val_grad(x)
        g = np.clip(g, -1e3, 1e3)
        v = beta * v - lr * g
        x = x + v
    return rosen_val_grad(x)[0]

def opt_rmsprop(x0, budget=300, lr=2e-2, rho=0.9, eps=1e-8):
    x = x0.copy(); s = np.zeros_like(x)
    for _ in range(budget):
        _, g = rosen_val_grad(x)
        s = rho * s + (1.0 - rho) * (g * g)
        x = x - lr * g / (np.sqrt(s) + eps)
    return rosen_val_grad(x)[0]

def opt_adam(x0, budget=300, lr=5e-2, b1=0.9, b2=0.999, eps=1e-8):
    x = x0.copy(); m = np.zeros_like(x); v = np.zeros_like(x)
    for t in range(1, budget + 1):
        _, g = rosen_val_grad(x)
        m = b1 * m + (1.0 - b1) * g
        v = b2 * v + (1.0 - b2) * (g * g)
        mh = m / (1.0 - b1**t)
        vh = v / (1.0 - b2**t)
        x = x - lr * mh / (np.sqrt(vh) + eps)
    return rosen_val_grad(x)[0]

def opt_lbfgs(x0, budget=300, m_hist=8):
    x = x0.copy()
    f, g = rosen_val_grad(x)
    evals = 1
    S, Y = [], []
    while evals < budget:
        # Two-loop recursion
        q = g.copy()
        alphas = []
        for s, y in zip(reversed(S), reversed(Y)):
            rho = 1.0 / (float(y @ s) + 1e-18)
            a = rho * float(s @ q)
            alphas.append(a)
            q = q - a * y
        if S:
            gamma = float(S[-1] @ Y[-1]) / (float(Y[-1] @ Y[-1]) + 1e-18)
            r = gamma * q
        else:
            r = q / (np.linalg.norm(q) + 1.0)
        for s, y, a in zip(S, Y, reversed(alphas)):
            rho = 1.0 / (float(y @ s) + 1e-18)
            b = rho * float(y @ r)
            r = r + s * (a - b)
        p = -r
        if float(g @ p) >= 0:
            p = -g / (np.linalg.norm(g) + 1.0)
            S.clear(); Y.clear()
        # Armijo backtracking line search (counting every gradient eval fairly)
        step = 1.0
        c1 = 1e-4
        gp = float(g @ p)
        accepted = False
        while evals < budget:
            xn = x + step * p
            fn, gn = rosen_val_grad(xn)
            evals += 1
            if fn <= f + c1 * step * gp or step < 1e-8:
                s_vec = xn - x; y_vec = gn - g
                if float(y_vec @ s_vec) > 1e-12:
                    S.append(s_vec); Y.append(y_vec)
                    if len(S) > m_hist: S.pop(0); Y.pop(0)
                x, f, g = xn, fn, gn
                accepted = True
                break
            step *= 0.5
        if not accepted or f < 1e-12:
            break
    return f

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return (0.0 if sd < 1e-12 else float(np.mean(d) / (sd / math.sqrt(len(d))))), float(np.mean(d))

def self_test():
    x = np.ones(6)
    v, g = rosen_val_grad(x)
    assert abs(v) < 1e-12 and np.linalg.norm(g) < 1e-12
    x0 = np.array([-1.2, 1.0, -0.8, 0.9, -0.5, 0.7])
    assert opt_lbfgs(x0, budget=250) < 1e-2
    print("[PASS] P11 Rosenbrock optimizer self-test")

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Momentum-GD", "RMSProp", "Adam", "L-BFGS"]
    log_losses = {m: [] for m in methods}
    raw_losses = {m: [] for m in methods}
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        x0 = rng.uniform(-1.5, 1.5, size=12)
        res = {
            "Momentum-GD": opt_momentum(x0, 300),
            "RMSProp": opt_rmsprop(x0, 300),
            "Adam": opt_adam(x0, 300),
            "L-BFGS": opt_lbfgs(x0, 300),
        }
        for m in methods:
            raw_losses[m].append(res[m])
            log_losses[m].append(math.log10(max(res[m], 1e-12)))

    t_lb_ad, d_lb_ad = paired_t(log_losses["L-BFGS"], log_losses["Adam"])
    t_lb_rm, d_lb_rm = paired_t(log_losses["L-BFGS"], log_losses["RMSProp"])
    t_lb_mo, d_lb_mo = paired_t(log_losses["L-BFGS"], log_losses["Momentum-GD"])

    # H1: L-BFGS achieves significantly lower log10(loss) than Adam, RMSProp, and Momentum-GD under equal 300 grad-eval budget
    if t_lb_ad < -T_CRIT and t_lb_rm < -T_CRIT and t_lb_mo < -T_CRIT:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif t_lb_mo < -T_CRIT and (t_lb_ad < -T_CRIT or t_lb_rm < -T_CRIT):
        verdict, verdict_en = "部分成立", "PARTIAL"
    else:
        verdict, verdict_en = "已否证", "FALSIFIED"

    summary = {
        "batch_id": "20261231-gem-38g5",
        "slot": "P11",
        "seeds": SEEDS,
        "budget_grad_evals": 300,
        "mean_log10_loss": {m: round(float(np.mean(log_losses[m])), 4) for m in methods},
        "std_log10_loss": {m: round(float(np.std(log_losses[m], ddof=1)), 4) for m in methods},
        "median_raw_loss": {m: round(float(np.median(raw_losses[m])), 5) for m in methods},
        "paired_t_log10_loss": {
            "LBFGS_vs_Adam": {"t": round(t_lb_ad, 3), "mean_diff": round(d_lb_ad, 4)},
            "LBFGS_vs_RMSProp": {"t": round(t_lb_rm, 3), "mean_diff": round(d_lb_rm, 4)},
            "LBFGS_vs_Momentum": {"t": round(t_lb_mo, 3), "mean_diff": round(d_lb_mo, 4)},
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(8.2, 4.5), dpi=130)
    ms = [np.mean(log_losses[m]) for m in methods]
    ss = [np.std(log_losses[m], ddof=1) for m in methods]
    colors = ["#6e7681", "#ffa657", "#58a6ff", "#3fb950"]
    bars = ax.bar(methods, ms, yerr=ss, capsize=5, color=colors)
    lo = min(m - s for m, s in zip(ms, ss))
    hi = max(m + s for m, s in zip(ms, ss))
    span = max(hi - lo, 1.0)
    ax.set_ylim(lo - span * 0.22, hi + span * 0.22)
    ax.axhline(0, color="#30363d", linewidth=0.8)
    for b_bar, val, err in zip(bars, ms, ss):
        y_txt = (val + err + span * 0.04) if val >= 0 else (val - err - span * 0.05)
        va = "bottom" if val >= 0 else "top"
        ax.text(b_bar.get_x() + b_bar.get_width()/2, y_txt, f"{val:.2f}", ha="center", va=va, fontsize=9)
    ax.set_ylabel("Final log10(Rosenbrock Loss) (lower=better)")
    ax.set_title(f"P11 12-D Rosenbrock (300 Grad Evals, Verdict: {verdict_en})", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test: self_test()
    else: run_benchmark()
