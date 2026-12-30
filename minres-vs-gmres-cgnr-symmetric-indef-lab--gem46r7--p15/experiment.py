#!/usr/bin/env python3
"""Exploratory Benchmark (P15): MINRES vs Full GMRES, CGNR & Preconditioned Richardson on Symmetric Indefinite Ax=b at exact K=24 matvecs."""

import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4601, 4613))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}

def paired_t(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    m = float(np.mean(diff))
    s = float(np.std(diff, ddof=1))
    if s < 1e-15:
        t = 0.0 if abs(m) < 1e-15 else math.copysign(999.0, m)
    else:
        t = m / (s / math.sqrt(n))
    return m, s, t

def plot_two_regime_bars(out_path, title, ylabel, regimes, methods, summary):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    colors = ["#0284c7", "#f59e0b", "#10b981", "#8b5cf6"]
    for ax, reg in zip(axes, regimes):
        means = [summary[reg][m]["mean"] for m in methods]
        stds = [summary[reg][m]["std"] for m in methods]
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors[:len(methods)], alpha=0.88, edgecolor="#1e293b", linewidth=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=16, ha="right", fontsize=9)
        ax.set_title(reg, fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.axhline(0, color="#475569", linewidth=0.8)
        lo = min(m - s for m, s in zip(means, stds))
        hi = max(m + s for m, s in zip(means, stds))
        span = max(hi - lo, 1.0)
        ax.set_ylim(lo - 0.24 * span, hi + 0.24 * span)
        for idx, (m, s) in enumerate(zip(means, stds)):
            if m < 0:
                y_txt = m - s - 0.04 * span
                va = "top"
            else:
                y_txt = m + s + 0.04 * span
                va = "bottom"
            ax.text(idx, y_txt, f"{m:.2f}", ha="center", va=va, fontsize=8.5, fontweight="bold", color="#0f172a")
    fig.suptitle(title, fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=140)
    plt.close(fig)


def solve_gmres(A, b, max_mv):
    n = len(b)
    beta = np.linalg.norm(b)
    Q = np.zeros((n, max_mv + 1))
    H = np.zeros((max_mv + 1, max_mv))
    Q[:, 0] = b / beta
    m_eff = 0
    for k in range(max_mv):
        v = A @ Q[:, k]
        for j in range(k + 1):
            H[j, k] = np.dot(Q[:, j], v)
            v = v - H[j, k] * Q[:, j]
        H[k + 1, k] = np.linalg.norm(v)
        m_eff = k + 1
        if H[k + 1, k] < 1e-14:
            break
        Q[:, k + 1] = v / H[k + 1, k]
    e1 = np.zeros(m_eff + 1); e1[0] = beta
    y, *_ = np.linalg.lstsq(H[:m_eff + 1, :m_eff], e1, rcond=None)
    return Q[:, :m_eff] @ y

def solve_minres_lanczos(A, b, max_mv):
    """True O(1)-memory Paige-Saunders MINRES using progressive Givens rotations (zero basis matrix stored)."""
    n = len(b)
    beta1 = np.linalg.norm(b)
    if beta1 < 1e-15:
        return np.zeros(n)
    x = np.zeros(n)
    v_prev = np.zeros(n)
    v_curr = b / beta1
    w_prev2 = np.zeros(n)
    w_prev1 = np.zeros(n)
    beta_prev = 0.0
    c_prev, s_prev = 1.0, 0.0
    c_prev2, s_prev2 = 1.0, 0.0
    phi_bar = beta1
    for _ in range(max_mv):
        u = A @ v_curr - beta_prev * v_prev
        alpha = np.dot(v_curr, u)
        u = u - alpha * v_curr
        beta_next = np.linalg.norm(u)
        # Apply previous two Givens rotations to column [0, beta_prev, alpha, beta_next]
        # Standard orthogonal Givens G = [[c, s], [-s, c]] (G = I when c=1, s=0)
        eps = s_prev2 * beta_prev
        delta1 = c_prev2 * beta_prev
        delta2 = c_prev * delta1 + s_prev * alpha
        gamma1 = -s_prev * delta1 + c_prev * alpha
        gamma2 = math.hypot(gamma1, beta_next)
        if gamma2 < 1e-15:
            break
        c_curr = gamma1 / gamma2
        s_curr = beta_next / gamma2
        phi = c_curr * phi_bar
        phi_bar = -s_curr * phi_bar
        w_curr = (v_curr - delta2 * w_prev1 - eps * w_prev2) / gamma2
        x = x + phi * w_curr
        if beta_next < 1e-14:
            break
        v_prev, v_curr, beta_prev = v_curr, u / beta_next, beta_next
        w_prev2, w_prev1 = w_prev1, w_curr
        c_prev2, s_prev2 = c_prev, s_prev
        c_prev, s_prev = c_curr, s_curr
    return x

def solve_cgnr(A, b, max_mv):
    """CG on normal equations A^T A x = A^T b (2 matvecs per iteration -> max_mv // 2 iterations)."""
    n = len(b)
    x = np.zeros(n)
    r = b.copy()
    z = A.T @ r  # 1 matvec
    p = z.copy()
    mv = 1
    z_norm2 = np.dot(z, z)
    while mv + 2 <= max_mv:
        w = A @ p; mv += 1
        denom = np.dot(w, w)
        if denom < 1e-30: break
        alpha = z_norm2 / denom
        x = x + alpha * p
        r = r - alpha * w
        z_new = A.T @ r; mv += 1
        z_new_norm2 = np.dot(z_new, z_new)
        if z_norm2 < 1e-30: break
        p = z_new + (z_new_norm2 / z_norm2) * p
        z_norm2 = z_new_norm2
    return x

def solve_richardson_normal(A, b, max_mv):
    """Budget-honest Richardson on normal equations: 4 matvecs for power-iteration ||A||_2 bound, remaining matvecs for iterations."""
    n = len(b)
    v = b / max(np.linalg.norm(b), 1e-15)
    mv = 0
    for _ in range(2):
        w = A @ v; mv += 1
        v = A.T @ w; mv += 1
        nv = np.linalg.norm(v)
        if nv > 1e-15:
            v = v / nv
    smax2 = float(np.dot(A @ v, A @ v)) if False else max(nv, 1e-12)
    step = 0.9 / smax2
    x = np.zeros(n)
    while mv + 2 <= max_mv:
        r = b - A @ x; mv += 1
        g = A.T @ r; mv += 1
        x = x + step * g
    return x

def run():
    N = 90
    MAX_MV = 24
    methods = ["MINRES", "Full_GMRES", "CGNR", "Richardson_Normal"]
    regimes = ["well_separated_indef", "clustered_near_zero"]
    raw = {r: {m: [] for m in methods} for r in regimes}
    censor = {r: {m: 0 for m in methods} for r in regimes}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        Q, _ = np.linalg.qr(rng.standard_normal((N, N)))
        b = rng.standard_normal(N)
        b /= np.linalg.norm(b)

        # Regime 1: Well-separated symmetric indefinite eigenvalues in [-8, -2] U [2, 8]
        e1_neg = -np.linspace(2.0, 8.0, N // 2) + rng.uniform(-0.1, 0.1, N // 2)
        e1_pos = np.linspace(2.0, 8.0, N - N // 2) + rng.uniform(-0.1, 0.1, N - N // 2)
        A1 = (Q * np.concatenate([e1_neg, e1_pos])) @ Q.T

        # Regime 2: Ill-conditioned symmetric indefinite with eigenvalues clustered near 0: [-10, -0.15] U [0.15, 10]
        e2_neg = -np.geomspace(0.15, 10.0, N // 2)
        e2_pos = np.geomspace(0.15, 10.0, N - N // 2)
        A2 = (Q * np.concatenate([e2_neg, e2_pos])) @ Q.T

        for reg, A in [("well_separated_indef", A1), ("clustered_near_zero", A2)]:
            sols = {
                "MINRES": solve_minres_lanczos(A, b, MAX_MV),
                "Full_GMRES": solve_gmres(A, b, MAX_MV),
                "CGNR": solve_cgnr(A, b, MAX_MV),
                "Richardson_Normal": solve_richardson_normal(A, b, MAX_MV),
            }
            for m, xh in sols.items():
                rel_res = float(np.linalg.norm(b - A @ xh) / np.linalg.norm(b))
                if rel_res < 1e-14:
                    censor[reg][m] += 1
                    rel_res = 1e-14
                raw[reg][m].append(math.log10(rel_res))

    summary, ttests, wins = {}, {}, {}
    for reg in regimes:
        summary[reg] = {m: {"mean": float(np.mean(raw[reg][m])), "std": float(np.std(raw[reg][m], ddof=1)), "censored": censor[reg][m]} for m in methods}
        ttests[reg] = {}
        w_cnt = 0
        for b in methods[1:]:
            dm, ds, t = paired_t(raw[reg]["MINRES"], raw[reg][b])
            if abs(dm) < 1e-9:
                t = 0.0
            sig = (dm < -1e-3 and t < -T_CRIT_DF11)
            if sig: w_cnt += 1
            ttests[reg][f"MINRES_vs_{b}"] = {"diff_mean": round(dm, 4), "t_stat": round(t, 3), "sig_better": sig}
        wins[reg] = f"{w_cnt}/3"

    w1 = int(wins["well_separated_indef"].split("/")[0])
    w2 = int(wins["clustered_near_zero"].split("/")[0])
    if w1 == 3 and w2 == 3:
        verdict = "成立"
    elif w1 == 3 or w2 == 3:
        verdict = "有条件成立"
    elif w1 >= 1 or w2 >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "P15_minres_vs_gmres_cgnr",
        "budget": f"Exact K={MAX_MV} matrix-vector products on n={N} symmetric indefinite Ax=b",
        "seeds": SEEDS,
        "metric": "log10(relative_residual) (lower is better)",
        "summary": summary,
        "paired_t_tests": ttests,
        "wins": wins,
        "official_verdict": verdict,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    plot_two_regime_bars(os.path.join(out_dir, "benchmark_plot.png"),
                         f"P15: MINRES vs GMRES / CGNR / Richardson (K={MAX_MV} matvecs, 12 Seeds) - {VERDICT_EN[verdict]}",
                         "log10(Relative Residual) [lower is better]", regimes, methods, summary)
    print("P15:", verdict, wins, {r: {m: round(summary[r][m]["mean"], 2) for m in methods} for r in regimes})

if __name__ == "__main__":
    run()
