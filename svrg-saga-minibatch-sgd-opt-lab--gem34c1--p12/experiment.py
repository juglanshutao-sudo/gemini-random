#!/usr/bin/env python3
"""
P12 Exploratory R&D Lab: Variance-Reduced Stochastic Optimization (SVRG & SAGA) vs SGD & Full-GD
on L2-Regularized Logistic Regression at matched exact gradient-evaluation budgets (12 seeds: 3401..3412).
"""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3401, 3413))
T_CRIT_11 = 2.201

def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35.0, 35.0)))

def loss_fn(X, y, w, lam):
    z = X @ w
    return float(np.mean(np.logaddexp(0.0, z) - y * z) + 0.5 * lam * np.dot(w, w))

def full_grad(X, y, w, lam):
    p = sigmoid(X @ w)
    return (X.T @ (p - y)) / len(y) + lam * w

def sample_grad(xi, yi, w, lam):
    p = 1.0 / (1.0 + math.exp(-max(-35.0, min(35.0, float(np.dot(xi, w))))))
    return (p - yi) * xi + lam * w

def make_logistic_data(regime: str, rng: np.random.Generator, n=320, d=20):
    if regime == "well_conditioned":
        X = rng.normal(0.0, 1.0, size=(n, d))
        lam = 1e-2
    else:
        # Ill-conditioned feature spectrum (condition number ~ 400)
        scales = np.geomspace(1.0, 0.05, d)
        X = rng.normal(0.0, 1.0, size=(n, d)) * scales
        lam = 2e-3
    w_star = rng.normal(0.0, 0.8, size=d)
    probs = sigmoid(X @ w_star)
    y = (rng.random(n) < probs).astype(float)
    # Lipschitz constant L of single sample gradient <= 0.25 * max ||x_i||^2 + lam
    L_max = 0.25 * float(np.max(np.sum(X * X, axis=1))) + lam
    L_full = 0.25 * float(np.linalg.norm(X, ord=2) ** 2) / n + lam
    return X, y, lam, L_max, L_full

def compute_opt_loss(X, y, lam, L_full):
    w = np.zeros(X.shape[1])
    # High-precision Newton-IRLS to find f* accurately
    for _ in range(30):
        p = sigmoid(X @ w)
        g = (X.T @ (p - y)) / len(y) + lam * w
        W = p * (1.0 - p)
        H = (X.T * W) @ X / len(y) + lam * np.eye(X.shape[1])
        step = np.linalg.solve(H + 1e-10 * np.eye(X.shape[1]), g)
        w -= step
        if np.linalg.norm(step) < 1e-12:
            break
    return loss_fn(X, y, w, lam)

def run_optimizers(X, y, lam, L_max, L_full, f_star, rng, budget_passes=30):
    n, d = X.shape
    total_evals = budget_passes * n

    # 1. Full-GD (each step costs n evals -> budget_passes steps)
    w_gd = np.zeros(d)
    eta_gd = 1.0 / L_full
    for _ in range(budget_passes):
        w_gd -= eta_gd * full_grad(X, y, w_gd, lam)
    gap_gd = max(1e-14, loss_fn(X, y, w_gd, lam) - f_star)

    # 2. SGD-Decay (total_evals single-sample steps)
    w_sgd = np.zeros(d)
    eta0 = 1.0 / L_max
    for t in range(1, total_evals + 1):
        i = int(rng.integers(0, n))
        eta = eta0 / (1.0 + 0.002 * t)
        w_sgd -= eta * sample_grad(X[i], y[i], w_sgd, lam)
    gap_sgd = max(1e-14, loss_fn(X, y, w_sgd, lam) - f_star)

    # 3. SVRG (outer snapshot costs n evals + m=2n inner steps costing 2 evals each => 5n evals/epoch; budget_passes/5 epochs)
    w_svrg = np.zeros(d)
    eta_svrg = 0.25 / L_max
    m_inner = 2 * n
    evals = 0
    while evals + n < total_evals:
        w_snap = w_svrg.copy()
        mu = full_grad(X, y, w_snap, lam)
        evals += n
        for _ in range(m_inner):
            if evals + 2 > total_evals:
                break
            i = int(rng.integers(0, n))
            g_cur = sample_grad(X[i], y[i], w_svrg, lam)
            g_old = sample_grad(X[i], y[i], w_snap, lam)
            w_svrg -= eta_svrg * (g_cur - g_old + mu)
            evals += 2
    gap_svrg = max(1e-14, loss_fn(X, y, w_svrg, lam) - f_star)

    # 4. SAGA (init table costs n evals, then 1 eval/step)
    w_saga = np.zeros(d)
    G_tab = np.zeros((n, d))
    for i in range(n):
        G_tab[i] = sample_grad(X[i], y[i], w_saga, lam)
    g_avg = np.mean(G_tab, axis=0)
    eta_saga = 0.25 / L_max
    for _ in range(total_evals - n):
        i = int(rng.integers(0, n))
        g_new = sample_grad(X[i], y[i], w_saga, lam)
        g_old = G_tab[i].copy()
        w_saga -= eta_saga * (g_new - g_old + g_avg)
        g_avg += (g_new - g_old) / n
        G_tab[i] = g_new
    gap_saga = max(1e-14, loss_fn(X, y, w_saga, lam) - f_star)

    return {
        "Full-GD": math.log10(gap_gd),
        "SGD-Decay": math.log10(gap_sgd),
        "SVRG": math.log10(gap_svrg),
        "SAGA": math.log10(gap_saga),
    }

def paired_t(a, b):
    d = np.array(a) - np.array(b)
    mean_d = float(np.mean(d))
    sd_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(d))) if sd_d > 1e-12 else 0.0
    return {
        "mean_diff": round(mean_d, 5),
        "sd_diff": round(sd_d, 5),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": int(np.sum(d < 0)),
        "total_seeds": len(d),
    }

def run_self_test() -> int:
    rng = np.random.default_rng(7)
    X = rng.normal(0, 1, size=(20, 4))
    y = (rng.random(20) > 0.5).astype(float)
    w = rng.normal(0, 0.3, size=4)
    lam = 0.05
    g = full_grad(X, y, w, lam)
    eps = 1e-6
    fd = np.zeros(4)
    for j in range(4):
        wp, wm = w.copy(), w.copy()
        wp[j] += eps; wm[j] -= eps
        fd[j] = (loss_fn(X, y, wp, lam) - loss_fn(X, y, wm, lam)) / (2 * eps)
    assert np.allclose(g, fd, atol=1e-6), "Full gradient finite-diff mismatch"
    avg_sg = np.mean([sample_grad(X[i], y[i], w, lam) for i in range(20)], axis=0)
    assert np.allclose(g, avg_sg, atol=1e-12), "Sample grad average != full grad"
    print("P12 self-test: 2/2 logistic gradient & unbiasedness checks PASSED")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        raise SystemExit(run_self_test())

    methods = ["Full-GD", "SGD-Decay", "SVRG", "SAGA"]
    regimes = ["well_conditioned", "ill_conditioned"]
    per_seed = {r: {m: [] for m in methods} for r in regimes}

    for seed in SEEDS:
        for reg in regimes:
            data_rng = np.random.default_rng(seed * 10 + (1 if reg == "well_conditioned" else 2))
            opt_rng = np.random.default_rng(seed * 100 + (1 if reg == "well_conditioned" else 2))
            X, y, lam, L_max, L_full = make_logistic_data(reg, data_rng)
            f_star = compute_opt_loss(X, y, lam, L_full)
            res = run_optimizers(X, y, lam, L_max, L_full, f_star, opt_rng, budget_passes=30)
            for m in methods:
                per_seed[reg][m].append(round(res[m], 4))

    summary = {
        r: {
            m: {"log10_gap_mean": round(float(np.mean(per_seed[r][m])), 3), "log10_gap_sd": round(float(np.std(per_seed[r][m], ddof=1)), 3)}
            for m in methods
        }
        for r in regimes
    }
    tests = {
        "well_svrg_vs_sgd": paired_t(per_seed["well_conditioned"]["SVRG"], per_seed["well_conditioned"]["SGD-Decay"]),
        "well_saga_vs_sgd": paired_t(per_seed["well_conditioned"]["SAGA"], per_seed["well_conditioned"]["SGD-Decay"]),
        "ill_saga_vs_gd": paired_t(per_seed["ill_conditioned"]["SAGA"], per_seed["ill_conditioned"]["Full-GD"]),
        "ill_svrg_vs_gd": paired_t(per_seed["ill_conditioned"]["SVRG"], per_seed["ill_conditioned"]["Full-GD"]),
        "ill_saga_vs_svrg": paired_t(per_seed["ill_conditioned"]["SAGA"], per_seed["ill_conditioned"]["SVRG"]),
    }
    c1 = tests["well_svrg_vs_sgd"]["significant"] and tests["well_svrg_vs_sgd"]["mean_diff"] < 0
    c2 = tests["well_saga_vs_sgd"]["significant"] and tests["well_saga_vs_sgd"]["mean_diff"] < 0
    c3 = tests["ill_saga_vs_gd"]["significant"] and tests["ill_saga_vs_gd"]["mean_diff"] < 0
    c4 = tests["ill_svrg_vs_gd"]["significant"] and tests["ill_svrg_vs_gd"]["mean_diff"] < 0
    if c1 and c2 and c3 and c4:
        verdict, verdict_en = "成立", "Supported"
    elif (c1 or c2) and (c3 or c4):
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    out = {
        "project_id": "svrg-saga-minibatch-sgd-opt-lab--gem34c1--p12",
        "seeds": SEEDS,
        "budget_passes": 30,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_well_svrg_beats_sgd": c1,
            "c2_well_saga_beats_sgd": c2,
            "c3_ill_saga_beats_gd": c3,
            "c4_ill_svrg_beats_gd": c4,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
        "per_seed": per_seed,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=130)
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    titles = [("well_conditioned", "Well-Conditioned Logistic (30 passes)"), ("ill_conditioned", "Ill-Conditioned Logistic (30 passes)")]
    for ax, (reg, title) in zip(axes, titles):
        means = [summary[reg][m]["log10_gap_mean"] for m in methods]
        sds = [summary[reg][m]["log10_gap_sd"] for m in methods]
        bars = ax.bar(methods, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", alpha=0.9)
        ax.axhline(0, color="#334155", linewidth=0.8)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("log10(f(w) - f*)  (more negative = better)")
        ax.grid(axis="y", alpha=0.3)
        ymin = min(m - s for m, s in zip(means, sds))
        ax.set_ylim(ymin * 1.18, 0.4)
        for b, val, sd in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width() / 2, val - sd - abs(ymin) * 0.03, f"{val:.1f}", ha="center", va="top", fontsize=9, color="#0f172a", fontweight="bold")
    fig.suptitle(f"P12: Full-GD vs SGD vs SVRG vs SAGA (12 seeds) — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)
    print(f"P12 done: verdict={verdict} ({verdict_en}) | c1={c1} c2={c2} c3={c3} c4={c4}")

if __name__ == "__main__":
    main()
