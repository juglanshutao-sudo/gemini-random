#!/usr/bin/env python3
"""Exploratory R&D (P11): Adaptive First-Order Optimizers (SGD-Momentum, AdaGrad, RMSProp, Adam, AdamW)."""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3501, 3513))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_d = float(np.mean(d))
    sd_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(d))) if sd_d > 1e-15 else (float("inf") if mean_d > 0 else float("-inf"))
    wins = int(np.sum(d < 0))
    return {"mean_diff": round(mean_d, 5), "sd_diff": round(sd_d, 5), "t_stat": round(t_stat, 4), "wins": wins, "n": len(d), "significant": abs(t_stat) > T_CRIT}

def run_scenario(seed, scenario, steps=300):
    rng = np.random.default_rng(seed)
    d = 20
    if scenario == "anisotropic_sparse":
        eig = np.geomspace(1.0, 200.0, d)
        w_true = rng.normal(0.0, 1.0, d)
        wd = 0.05
        sparse_p = 0.25
        noise_sd = 0.25
    else:
        eig = np.linspace(1.0, 2.0, d)
        w_true = rng.normal(0.0, 1.0, d)
        wd = 0.20
        sparse_p = 1.0
        noise_sd = 0.35

    # Objective: f(w) = 0.5 * sum(eig * (w - w_true)^2) + 0.5 * wd * ||w||^2
    # Exact minimizer: w* = (eig / (eig + wd)) * w_true
    w_star = (eig / (eig + wd)) * w_true
    def obj(w):
        return 0.5 * float(np.sum(eig * (w - w_true)**2) + wd * np.sum(w**2))
    f_star = obj(w_star)

    # Pre-generate common stochastic masks & noise for fair paired comparison
    masks = (rng.random((steps, d)) < sparse_p).astype(float) / sparse_p
    noises = rng.normal(0.0, noise_sd, (steps, d))
    w0 = rng.normal(0.0, 1.5, d)

    def grad_data(w, t):
        return masks[t] * (eig * (w - w_true)) + noises[t]

    results = {}
    # 1. SGD-Momentum
    w = w0.copy(); v = np.zeros(d)
    lr = 0.0004 if scenario == "anisotropic_sparse" else 0.04
    for t in range(steps):
        g = grad_data(w, t) + wd * w
        v = 0.9 * v + g
        w = w - lr * v
    results["SGD-Momentum"] = math.log10(max(obj(w) - f_star, 1e-12))

    # 2. AdaGrad
    w = w0.copy(); G = np.zeros(d)
    lr = 0.45 if scenario == "anisotropic_sparse" else 0.35
    for t in range(steps):
        g = grad_data(w, t) + wd * w
        G += g * g
        w = w - lr * g / (np.sqrt(G) + 1e-8)
    results["AdaGrad"] = math.log10(max(obj(w) - f_star, 1e-12))

    # 3. RMSProp
    w = w0.copy(); sq = np.zeros(d)
    lr = 0.05 if scenario == "anisotropic_sparse" else 0.04
    for t in range(steps):
        g = grad_data(w, t) + wd * w
        sq = 0.9 * sq + 0.1 * (g * g)
        w = w - lr * g / (np.sqrt(sq) + 1e-8)
    results["RMSProp"] = math.log10(max(obj(w) - f_star, 1e-12))

    # 4. Adam (coupled L2)
    w = w0.copy(); m = np.zeros(d); v = np.zeros(d)
    lr = 0.08 if scenario == "anisotropic_sparse" else 0.06
    for t in range(1, steps + 1):
        g = grad_data(w, t - 1) + wd * w
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * (g * g)
        mh = m / (1.0 - 0.9**t); vh = v / (1.0 - 0.999**t)
        w = w - lr * mh / (np.sqrt(vh) + 1e-8)
    results["Adam"] = math.log10(max(obj(w) - f_star, 1e-12))

    # 5. AdamW (decoupled weight decay)
    w = w0.copy(); m = np.zeros(d); v = np.zeros(d)
    lr = 0.08 if scenario == "anisotropic_sparse" else 0.06
    for t in range(1, steps + 1):
        g = grad_data(w, t - 1)
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * (g * g)
        mh = m / (1.0 - 0.9**t); vh = v / (1.0 - 0.999**t)
        w = w * (1.0 - lr * wd) - lr * mh / (np.sqrt(vh) + 1e-8)
    results["AdamW"] = math.log10(max(obj(w) - f_star, 1e-12))
    return results

def run_all():
    methods = ["SGD-Momentum", "AdaGrad", "RMSProp", "Adam", "AdamW"]
    out = {"seeds": SEEDS, "scenarios": {}, "paired_tests": {}}
    for sc in ("anisotropic_sparse", "isotropic_noisy"):
        raw = {m: [] for m in methods}
        for s in SEEDS:
            r = run_scenario(s, sc)
            for m in methods:
                raw[m].append(r[m])
        out["scenarios"][sc] = {
            m: {"mean": round(float(np.mean(raw[m])), 4), "sd": round(float(np.std(raw[m], ddof=1)), 4), "values": [round(x, 5) for x in raw[m]]}
            for m in methods
        }
        out[f"_raw_{sc}"] = raw

    a = out.pop("_raw_anisotropic_sparse")
    b = out.pop("_raw_isotropic_noisy")
    out["paired_tests"]["aniso_adam_vs_sgdm"] = paired_t(a["Adam"], a["SGD-Momentum"])
    out["paired_tests"]["aniso_adam_vs_adagrad"] = paired_t(a["Adam"], a["AdaGrad"])
    out["paired_tests"]["aniso_adamw_vs_adam"] = paired_t(a["AdamW"], a["Adam"])
    out["paired_tests"]["iso_adam_vs_sgdm"] = paired_t(b["Adam"], b["SGD-Momentum"])
    out["paired_tests"]["iso_adam_vs_adagrad"] = paired_t(b["Adam"], b["AdaGrad"])
    out["paired_tests"]["iso_adamw_vs_adam"] = paired_t(b["AdamW"], b["Adam"])

    # Determine honest verdict
    if out["paired_tests"]["aniso_adam_vs_sgdm"]["significant"] and out["paired_tests"]["aniso_adam_vs_sgdm"]["mean_diff"] < 0:
        if out["paired_tests"]["iso_adamw_vs_adam"]["significant"] and out["paired_tests"]["iso_adamw_vs_adam"]["mean_diff"] < 0:
            verdict = "成立"
        else:
            verdict = "部分成立"
    else:
        verdict = "已否证"
    out["verdict"] = verdict

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    colors = ["#64748b", "#0ea5e9", "#8b5cf6", "#f59e0b", "#10b981"]
    for ax, (sc, title) in zip(axes, [("anisotropic_sparse", "Anisotropic Sparse-Grad (kappa=200)"), ("isotropic_noisy", "Isotropic Noisy (kappa=2, wd=0.2)")]):
        means = [out["scenarios"][sc][m]["mean"] for m in methods]
        sds = [out["scenarios"][sc][m]["sd"] for m in methods]
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        ymin = min(m - s for m, s in zip(means, sds))
        ymax = max(m + s for m, s in zip(means, sds))
        span = max(ymax - ymin, 1.0)
        ax.set_ylim(ymin - 0.25 * span, ymax + 0.28 * span)
        for xi, m, s in zip(x, means, sds):
            va = "bottom" if m >= 0 else "top"
            y_pos = (m + s + 0.04 * span) if m >= 0 else (m - s - 0.04 * span)
            ax.text(xi, y_pos, f"{m:.2f}", ha="center", va=va, fontsize=8.5, fontweight="bold")
        ax.axhline(0, color="#334155", linewidth=0.7)
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=18, ha="right", fontsize=8.5)
        ax.set_ylabel("Final log10(f(w) - f*) [lower is better]")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    en_v = {"成立": "Supported", "部分成立": "Partially Supported", "有条件成立": "Conditionally Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"P11 Adaptive First-Order Optimizers (12 seeds) | Verdict: {en_v}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close(fig)
    return out

def self_test():
    r1 = run_scenario(3501, "anisotropic_sparse", steps=80)
    r2 = run_scenario(3501, "isotropic_noisy", steps=80)
    assert all(math.isfinite(v) for v in r1.values())
    assert all(math.isfinite(v) for v in r2.values())
    print("P11 --self-test: 2/2 PASSED")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        res = run_all()
        print("P11 Verdict:", res["verdict"])
        for sc, vals in res["scenarios"].items():
            print(" ", sc, {k: f"{v['mean']}±{v['sd']}" for k, v in vals.items()})
        print("  Tests:", res["paired_tests"])
