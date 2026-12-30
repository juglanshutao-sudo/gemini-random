#!/usr/bin/env python3
"""
Batch 48 P12 Exploratory Lab (V3):
Golub-Kahan LSQR vs CGLS, Direct Normal Equations (Cholesky/LU on A^T A), and Barzilai-Borwein GD
on Moderately Conditioned vs Severely Ill-Conditioned Linear Least-Squares Problems.
Includes exact matvec count logging, Cholesky fallback tracking, and SVD lstsq precision oracle.
"""
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4801, 4813))
T_CRIT = 2.201
M_ROWS = 120
N_COLS = 36
MAX_ITERS = 120  # equal iterative matvec budget for LSQR, CGLS, BB-GD


def generate_ls_problem(rng, m, n, kappa, noise_level):
    G1 = rng.standard_normal((m, n))
    U, _ = np.linalg.qr(G1, mode="reduced")
    G2 = rng.standard_normal((n, n))
    V, _ = np.linalg.qr(G2)
    s = np.geomspace(1.0, 1.0 / kappa, n)
    A = (U * s) @ V.T
    x_true = rng.standard_normal(n)
    x_true /= np.linalg.norm(x_true)
    raw_noise = rng.standard_normal(m)
    r_perp = raw_noise - U @ (U.T @ raw_noise)
    r_perp = r_perp / max(np.linalg.norm(r_perp), 1e-12) * noise_level
    b = A @ x_true + r_perp
    return A, b, x_true


def solve_lsqr(A, b, max_iters):
    _, n = A.shape
    x = np.zeros(n)
    av_calls, atu_calls = 0, 0
    beta = float(np.linalg.norm(b))
    if beta == 0.0:
        return x, (av_calls, atu_calls)
    u = b / beta
    v = A.T @ u
    atu_calls += 1
    alpha = float(np.linalg.norm(v))
    if alpha == 0.0:
        return x, (av_calls, atu_calls)
    v = v / alpha
    w = v.copy()
    phi_bar = beta
    rho_bar = alpha

    for _ in range(max_iters):
        u_next = A @ v - alpha * u
        av_calls += 1
        beta = float(np.linalg.norm(u_next))
        if beta > 0.0:
            u = u_next / beta
        v_next = A.T @ u - beta * v
        atu_calls += 1
        alpha = float(np.linalg.norm(v_next))
        if alpha > 0.0:
            v = v_next / alpha

        rho = math.hypot(rho_bar, beta)
        if rho <= 1e-30:
            break
        c = rho_bar / rho
        s = beta / rho
        theta = s * alpha
        rho_bar = -c * alpha
        phi = c * phi_bar
        phi_bar = s * phi_bar

        x = x + (phi / rho) * w
        w = v - (theta / rho) * w
    return x, (av_calls, atu_calls)


def solve_cgls(A, b, max_iters):
    _, n = A.shape
    x = np.zeros(n)
    r = b.copy()
    s = A.T @ r
    av_calls, atu_calls = 0, 1
    p = s.copy()
    gamma = float(np.dot(s, s))
    for _ in range(max_iters):
        if gamma <= 1e-32:
            break
        q = A @ p
        av_calls += 1
        denom = float(np.dot(q, q))
        if denom <= 1e-32:
            break
        alpha = gamma / denom
        x = x + alpha * p
        r = r - alpha * q
        s = A.T @ r
        atu_calls += 1
        gamma_new = float(np.dot(s, s))
        beta = gamma_new / gamma
        p = s + beta * p
        gamma = gamma_new
    return x, (av_calls, atu_calls)


def solve_normal_eq(A, b):
    """Direct Normal Equations solve (A^T A) x = A^T b; tracks Cholesky fallback."""
    AtA = A.T @ A
    Atb = A.T @ b
    try:
        L = np.linalg.cholesky(AtA)
        y = np.linalg.solve(L, Atb)
        return np.linalg.solve(L.T, y), "cholesky"
    except np.linalg.LinAlgError:
        try:
            return np.linalg.solve(AtA, Atb), "lu_fallback"
        except np.linalg.LinAlgError:
            return np.linalg.lstsq(AtA, Atb, rcond=None)[0], "lstsq_fallback"


def solve_bb_gd(A, b, max_iters):
    _, n = A.shape
    x = np.zeros(n)
    # At x = 0, A@x - b = -b, so avoid redundant initial A@x matvec (matches LSQR/CGLS: 0 Av + 1 A^T u)
    g = -(A.T @ b)
    av_calls, atu_calls = 0, 1
    step = 0.5
    for k in range(max_iters):
        gnorm = float(np.linalg.norm(g))
        if gnorm <= 1e-15:
            break
        x_new = x - step * g
        r_new = A @ x_new - b
        av_calls += 1
        g_new = A.T @ r_new
        atu_calls += 1
        dx = x_new - x
        dg = g_new - g
        denom = float(np.dot(dg, dg)) if (k % 2 == 1) else float(np.dot(dx, dg))
        num = float(np.dot(dx, dg)) if (k % 2 == 1) else float(np.dot(dx, dx))
        if denom > 1e-30 and num > 0:
            step = min(max(num / denom, 1e-6), 1e4)
        else:
            step = 0.5
        x, g = x_new, g_new
    return x, (av_calls, atu_calls)


def paired_t_stats(vals_a, vals_b):
    diff = np.array(vals_a, dtype=float) - np.array(vals_b, dtype=float)
    dm = float(np.mean(diff))
    sd = float(np.std(diff, ddof=1))
    if abs(dm) < 1e-9:
        t_stat = 0.0
    elif sd < 1e-12:
        t_stat = -999.0 if dm < 0 else 999.0
    else:
        t_stat = dm / (sd / math.sqrt(len(diff)))
    return {
        "mean_diff": round(dm, 4),
        "std_diff": round(sd, 4),
        "t_stat": round(t_stat, 3),
        "df": len(diff) - 1,
        "t_crit": T_CRIT,
        "lsqr_significantly_better": bool(dm < -1e-3 and t_stat < -T_CRIT),
        "baseline_significantly_better": bool(dm > 1e-3 and t_stat > T_CRIT),
    }


def run_experiment():
    t0 = time.perf_counter()
    methods = ["lsqr", "cgls", "normal_eq", "bb_gd"]
    regimes = {
        "regime_a_moderate": {m: [] for m in methods},
        "regime_b_illcond": {m: [] for m in methods},
    }
    svd_oracle = {r: [] for r in regimes}
    neq_modes = {r: {"cholesky": 0, "lu_fallback": 0, "lstsq_fallback": 0} for r in regimes}
    matvec_log = {r: {} for r in regimes}
    floor_hits = {r: {m: 0 for m in methods} for r in regimes}
    FLOOR = 1e-15

    for seed in SEEDS:
        # Regime A: Moderate condition number kappa in [80, 200]
        rng_a = np.random.default_rng(seed * 10 + 1)
        kappa_a = float(rng_a.uniform(80.0, 200.0))
        A, b, x_true = generate_ls_problem(rng_a, M_ROWS, N_COLS, kappa_a, noise_level=0.05)
        x_lsqr, mv_lsqr = solve_lsqr(A, b, MAX_ITERS)
        x_cgls, mv_cgls = solve_cgls(A, b, MAX_ITERS)
        x_neq, neq_mode = solve_normal_eq(A, b)
        x_bb, mv_bb = solve_bb_gd(A, b, MAX_ITERS)
        x_svd = np.linalg.lstsq(A, b, rcond=None)[0]
        neq_modes["regime_a_moderate"][neq_mode] += 1
        matvec_log["regime_a_moderate"] = {"lsqr": mv_lsqr, "cgls": mv_cgls, "bb_gd": mv_bb, "normal_eq": "direct_O(mn^2)"}
        svd_oracle["regime_a_moderate"].append(math.log10(max(float(np.linalg.norm(x_svd - x_true) / np.linalg.norm(x_true)), FLOOR)))
        for m, sol in [("lsqr", x_lsqr), ("cgls", x_cgls), ("normal_eq", x_neq), ("bb_gd", x_bb)]:
            err = float(np.linalg.norm(sol - x_true) / np.linalg.norm(x_true))
            if err <= FLOOR:
                floor_hits["regime_a_moderate"][m] += 1
            regimes["regime_a_moderate"][m].append(math.log10(max(err, FLOOR)))

        # Regime B: Extreme ill-conditioning kappa in [2e8, 5e8] so cond(A^T A) ~ 1e17 > 1/eps_mach
        rng_b = np.random.default_rng(seed * 10 + 2)
        kappa_b = float(rng_b.uniform(2.0e8, 5.0e8))
        Ab, bb, x_true_b = generate_ls_problem(rng_b, M_ROWS, N_COLS, kappa_b, noise_level=1e-2)
        x_lsqr_b, mv_lsqr_b = solve_lsqr(Ab, bb, MAX_ITERS)
        x_cgls_b, mv_cgls_b = solve_cgls(Ab, bb, MAX_ITERS)
        x_neq_b, neq_mode_b = solve_normal_eq(Ab, bb)
        x_bb_b, mv_bb_b = solve_bb_gd(Ab, bb, MAX_ITERS)
        x_svd_b = np.linalg.lstsq(Ab, bb, rcond=None)[0]
        neq_modes["regime_b_illcond"][neq_mode_b] += 1
        matvec_log["regime_b_illcond"] = {"lsqr": mv_lsqr_b, "cgls": mv_cgls_b, "bb_gd": mv_bb_b, "normal_eq": "direct_O(mn^2)"}
        svd_oracle["regime_b_illcond"].append(math.log10(max(float(np.linalg.norm(x_svd_b - x_true_b) / np.linalg.norm(x_true_b)), FLOOR)))
        for m, sol in [("lsqr", x_lsqr_b), ("cgls", x_cgls_b), ("normal_eq", x_neq_b), ("bb_gd", x_bb_b)]:
            err = float(np.linalg.norm(sol - x_true_b) / np.linalg.norm(x_true_b))
            if err <= FLOOR:
                floor_hits["regime_b_illcond"][m] += 1
            regimes["regime_b_illcond"][m].append(math.log10(max(err, FLOOR)))

    summary = {}
    for rname, m_dict in regimes.items():
        means = {m: round(float(np.mean(v)), 4) for m, v in m_dict.items()}
        stds = {m: round(float(np.std(v, ddof=1)), 4) for m, v in m_dict.items()}
        comps = {f"lsqr_vs_{base}": paired_t_stats(m_dict["lsqr"], m_dict[base]) for base in ["cgls", "normal_eq", "bb_gd"]}
        summary[rname] = {
            "mean_log10_rel_err": means,
            "std_log10_rel_err": stds,
            "svd_oracle_mean_log10_rel_err": round(float(np.mean(svd_oracle[rname])), 4),
            "normal_eq_solver_modes": neq_modes[rname],
            "matvec_counts_av_atu": matvec_log[rname],
            "floor_censoring_hits": floor_hits[rname],
            "paired_tests": comps,
        }

    a_wins_all = all(v["lsqr_significantly_better"] for v in summary["regime_a_moderate"]["paired_tests"].values())
    b_wins_all = all(v["lsqr_significantly_better"] for v in summary["regime_b_illcond"]["paired_tests"].values())
    a_wins_any = any(v["lsqr_significantly_better"] for v in summary["regime_a_moderate"]["paired_tests"].values())
    b_wins_any = any(v["lsqr_significantly_better"] for v in summary["regime_b_illcond"]["paired_tests"].values())

    if a_wins_all and b_wins_all:
        verdict_zh, verdict_en = "成立", "SUPPORTED"
    elif b_wins_all and not a_wins_all:
        verdict_zh, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif a_wins_any or b_wins_any:
        verdict_zh, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_zh, verdict_en = "已否证", "REFUTED"

    out = {
        "project_id": "lsqr-vs-cgls-normal-eq-illcond-lab--gem48t9--p12",
        "budget": {
            "m": M_ROWS,
            "n": N_COLS,
            "max_iters": MAX_ITERS,
            "iterative_matvecs_per_solver": f"{MAX_ITERS} Av + {MAX_ITERS + 1} A^T u",
            "normal_eq_note": "Direct O(mn^2 + n^3) baseline (not matvec-capped); included to expose kappa^2 precision breakdown",
            "seeds": SEEDS,
        },
        "verdict_zh": verdict_zh,
        "verdict_en": verdict_en,
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "summary": summary,
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150)
    labels = ["LSQR (120it)", "CGLS (120it)", "Normal Eq (Direct)", "BB-GD (120it)"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    titles = [
        "Regime A: Moderate Conditioning (kappa ~ 1e2)",
        "Regime B: Extreme Ill-Conditioning (kappa ~ 3e8)",
    ]
    for ax, (rkey, title) in zip(axes, zip(["regime_a_moderate", "regime_b_illcond"], titles)):
        m_means = [summary[rkey]["mean_log10_rel_err"][m] for m in methods]
        m_stds = [summary[rkey]["std_log10_rel_err"][m] for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, m_means, yerr=m_stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.8)
        ax.axhline(0, color="#64748b", linewidth=0.7, linestyle="--")
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=8.8, rotation=8)
        ax.set_ylabel("Mean log10(Relative Error) (Lower is Better)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        for bar, val in zip(bars, m_means):
            y_txt = val - 0.55 if val < -1.0 else val + 0.30
            ax.text(bar.get_x() + bar.get_width() / 2.0, y_txt, f"{val:.2f}", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#0f172a")

    fig.suptitle(f"P12 Ill-Conditioned Least Squares Benchmark (V3) | Verdict: {verdict_en} (12 seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    run_experiment()
