#!/usr/bin/env python3
"""
P13 Exploratory R&D Lab: Nonsmooth L1 Convex Optimization — ISTA vs FISTA vs FISTA-Restart vs Cyclic-CD
across Well-Conditioned and Ill-Conditioned LASSO objectives (12 seeds: 3401..3412).
"""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3401, 3413))
T_CRIT_11 = 2.201

def soft_thresh_vec(v, thresh):
    return np.sign(v) * np.maximum(np.abs(v) - thresh, 0.0)

def lasso_obj(X, y, w, lam):
    r = X @ w - y
    return float(0.5 * np.dot(r, r) / len(y) + lam * np.sum(np.abs(w)))

def run_ista(X, y, lam, L, iters=120):
    n, p = X.shape
    w = np.zeros(p)
    step = 1.0 / L
    for _ in range(iters):
        g = (X.T @ (X @ w - y)) / n
        w = soft_thresh_vec(w - step * g, step * lam)
    return w

def run_fista(X, y, lam, L, iters=120, restart=False):
    n, p = X.shape
    w = np.zeros(p)
    z = np.zeros(p)
    t = 1.0
    step = 1.0 / L
    for _ in range(iters):
        g = (X.T @ (X @ z - y)) / n
        w_new = soft_thresh_vec(z - step * g, step * lam)
        # O'Donoghue-Candes gradient-scheme adaptive restart: (z - w_new)^T (w_new - w) > 0
        if restart and np.dot(z - w_new, w_new - w) > 0.0:
            t = 1.0
            z = w_new.copy()
        else:
            t_new = 0.5 * (1.0 + math.sqrt(1.0 + 4.0 * t * t))
            z = w_new + ((t - 1.0) / t_new) * (w_new - w)
            t = t_new
        w = w_new
    return w

def run_cyclic_cd(X, y, lam, iters=120):
    n, p = X.shape
    w = np.zeros(p)
    r = y.copy()
    col_sq = np.sum(X * X, axis=0) / n
    for _ in range(iters):
        for j in range(p):
            old = w[j]
            xj = X[:, j]
            rho = (xj @ r) / n + col_sq[j] * old
            if rho > lam:
                nw = (rho - lam) / col_sq[j]
            elif rho < -lam:
                nw = (rho + lam) / col_sq[j]
            else:
                nw = 0.0
            if nw != old:
                r -= xj * (nw - old)
                w[j] = nw
    return w

def make_lasso_problem(regime: str, rng: np.random.Generator, n=160, p=60):
    if regime == "well_conditioned":
        X = rng.normal(0.0, 1.0, size=(n, p))
        lam = 0.15
    else:
        # Strongly correlated Toeplitz covariance (rho=0.92) -> high condition number
        idx = np.arange(p)
        cov = 0.92 ** np.abs(idx[:, None] - idx[None, :])
        L_chol = np.linalg.cholesky(cov)
        X = rng.normal(0.0, 1.0, size=(n, p)) @ L_chol.T
        lam = 0.12
    w_true = np.zeros(p)
    w_true[:10] = rng.choice([-1.5, 1.5], size=10)
    y = X @ w_true + rng.normal(0.0, 0.5, size=n)
    L = float(np.linalg.norm(X, ord=2) ** 2) / n
    # Reference high-precision f* via 3000 iterations of FISTA-Restart
    w_star = run_fista(X, y, lam, L, iters=3000, restart=True)
    f_star = lasso_obj(X, y, w_star, lam)
    return X, y, lam, L, f_star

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
    rng = np.random.default_rng(13)
    X, y, lam, L, f_star = make_lasso_problem("well_conditioned", rng, n=80, p=20)
    w_f = run_fista(X, y, lam, L, iters=800, restart=True)
    w_c = run_cyclic_cd(X, y, lam, iters=800)
    assert abs(lasso_obj(X, y, w_f, lam) - lasso_obj(X, y, w_c, lam)) < 1e-8
    assert lasso_obj(X, y, run_ista(X, y, lam, L, iters=50), lam) >= f_star - 1e-10
    print("P13 self-test: 2/2 LASSO optimality & solver agreement checks PASSED")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        raise SystemExit(run_self_test())

    methods = ["ISTA", "FISTA", "FISTA-Restart", "Cyclic-CD"]
    regimes = ["well_conditioned", "ill_conditioned"]
    per_seed = {r: {m: [] for m in methods} for r in regimes}

    for seed in SEEDS:
        for reg in regimes:
            rng = np.random.default_rng(seed * 10 + (1 if reg == "well_conditioned" else 2))
            X, y, lam, L, f_star = make_lasso_problem(reg, rng)
            n_it = 25 if reg == "well_conditioned" else 120
            ws = {
                "ISTA": run_ista(X, y, lam, L, iters=n_it),
                "FISTA": run_fista(X, y, lam, L, iters=n_it, restart=False),
                "FISTA-Restart": run_fista(X, y, lam, L, iters=n_it, restart=True),
                "Cyclic-CD": run_cyclic_cd(X, y, lam, iters=n_it),
            }
            for m, w in ws.items():
                gap = max(1e-14, lasso_obj(X, y, w, lam) - f_star)
                per_seed[reg][m].append(round(math.log10(gap), 4))

    summary = {
        r: {
            m: {"log10_gap_mean": round(float(np.mean(per_seed[r][m])), 3), "log10_gap_sd": round(float(np.std(per_seed[r][m], ddof=1)), 3)}
            for m in methods
        }
        for r in regimes
    }
    tests = {
        "ill_fista_vs_ista": paired_t(per_seed["ill_conditioned"]["FISTA"], per_seed["ill_conditioned"]["ISTA"]),
        "ill_restart_vs_fista": paired_t(per_seed["ill_conditioned"]["FISTA-Restart"], per_seed["ill_conditioned"]["FISTA"]),
        "ill_cd_vs_fista": paired_t(per_seed["ill_conditioned"]["Cyclic-CD"], per_seed["ill_conditioned"]["FISTA"]),
        "well_restart_vs_ista": paired_t(per_seed["well_conditioned"]["FISTA-Restart"], per_seed["well_conditioned"]["ISTA"]),
    }
    c1 = tests["ill_fista_vs_ista"]["significant"] and tests["ill_fista_vs_ista"]["mean_diff"] < 0
    c2 = tests["ill_restart_vs_fista"]["significant"] and tests["ill_restart_vs_fista"]["mean_diff"] < 0
    c3 = tests["well_restart_vs_ista"]["significant"] and tests["well_restart_vs_ista"]["mean_diff"] < 0
    if c1 and c2 and c3:
        verdict, verdict_en = "成立", "Supported"
    elif c1 and c3:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    out = {
        "project_id": "fista-ista-proximal-lasso-lab--gem34c1--p13",
        "seeds": SEEDS,
        "iters_well": 25, "iters_ill": 120,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_ill_fista_beats_ista": c1,
            "c2_ill_restart_beats_fista": c2,
            "c3_well_restart_beats_ista": c3,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
        "per_seed": per_seed,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=130)
    colors = ["#64748b", "#38bdf8", "#10b981", "#f59e0b"]
    titles = [("well_conditioned", "Well-Conditioned LASSO (25 iters)"), ("ill_conditioned", "Ill-Conditioned Toeplitz LASSO (120 iters)")]
    for ax, (reg, title) in zip(axes, titles):
        means = [summary[reg][m]["log10_gap_mean"] for m in methods]
        sds = [summary[reg][m]["log10_gap_sd"] for m in methods]
        bars = ax.bar(methods, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", alpha=0.9)
        ax.axhline(0, color="#334155", linewidth=0.8)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("log10(F(w) - F*)  (more negative = better)")
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", rotation=15)
        ymin = min(m - s for m, s in zip(means, sds))
        ax.set_ylim(ymin * 1.16, 0.4)
        for b, val, sd in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width() / 2, val - sd - abs(ymin) * 0.03, f"{val:.1f}", ha="center", va="top", fontsize=9, fontweight="bold")
    fig.suptitle(f"P13: ISTA vs FISTA vs FISTA-Restart vs Cyclic-CD (12 seeds) — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)
    print(f"P13 done: verdict={verdict} ({verdict_en}) | c1={c1} c2={c2} c3={c3}")

if __name__ == "__main__":
    main()
