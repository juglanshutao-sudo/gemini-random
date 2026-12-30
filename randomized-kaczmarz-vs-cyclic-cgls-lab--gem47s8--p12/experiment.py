#!/usr/bin/env python3
"""Exploratory R&D Lab (P12, V3): Randomized Kaczmarz vs Cyclic Kaczmarz,
Row-Normalized CGLS, Unpreconditioned CGLS, and Gradient Descent.

Evaluates 12 fixed seeds (4701..4712) at equal row-access work budget (16 epochs = 16*m row ops)
with distinct RNG streams across two decoupled regimes:
1. hetero_coherent: coherent sorted rows with 100x heterogeneous row norms (base kappa=6).
2. ill_conditioned_uniform: coherent sorted rows with uniform row norms and high kappa=80.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(4701, 4713))
T_CRIT = 2.201
FLOOR = 1e-13


def make_system(rng, m: int, n: int, kappa: float, hetero: bool):
    u, _ = np.linalg.qr(rng.standard_normal((m, n)))
    v, _ = np.linalg.qr(rng.standard_normal((n, n)))
    s = np.geomspace(1.0, 1.0 / kappa, n)
    A = (u * s) @ v.T
    order = np.argsort(A[:, 0])
    A = A[order]
    if hetero:
        scales = np.geomspace(1.0, 100.0, m)
        rng.shuffle(scales)
        A = A * scales[:, None]
    x_star = rng.standard_normal(n)
    x_star /= np.linalg.norm(x_star)
    b = A @ x_star
    return A, b, x_star


def randomized_kaczmarz(A, b, x_star, epochs: int, rng):
    m, n = A.shape
    row_norms_sq = np.sum(A * A, axis=1)
    probs = row_norms_sq / np.sum(row_norms_sq)
    x = np.zeros(n)
    idx = rng.choice(m, size=epochs * m, p=probs)
    for i in idx:
        ai = A[i]
        r = b[i] - float(np.dot(ai, x))
        x = x + (r / row_norms_sq[i]) * ai
    return float(np.linalg.norm(x - x_star) / np.linalg.norm(x_star))


def cyclic_kaczmarz(A, b, x_star, epochs: int):
    m, n = A.shape
    row_norms_sq = np.sum(A * A, axis=1)
    x = np.zeros(n)
    for _ in range(epochs):
        for i in range(m):
            ai = A[i]
            r = b[i] - float(np.dot(ai, x))
            x = x + (r / row_norms_sq[i]) * ai
    return float(np.linalg.norm(x - x_star) / np.linalg.norm(x_star))


def cgls_solver(A, b, x_star, epochs: int, row_normalize: bool = False):
    """CGLS: 1 matvec A*p + 1 matvec A^T*r = 2 epochs of row access per iter."""
    if row_normalize:
        norms = np.linalg.norm(A, axis=1)
        A = A / norms[:, None]
        b = b / norms
    _, n = A.shape
    iters = max(1, epochs // 2)
    x = np.zeros(n)
    r = b.copy()
    s = A.T @ r
    p = s.copy()
    gamma = float(np.dot(s, s))
    for _ in range(iters):
        if gamma < 1e-30:
            break
        q = A @ p
        denom = float(np.dot(q, q))
        if denom < 1e-30:
            break
        alpha = gamma / denom
        x = x + alpha * p
        r = r - alpha * q
        s = A.T @ r
        gamma_new = float(np.dot(s, s))
        p = s + (gamma_new / gamma) * p
        gamma = gamma_new
    return float(np.linalg.norm(x - x_star) / np.linalg.norm(x_star))


def gd_solver(A, b, x_star, epochs: int):
    _, n = A.shape
    iters = max(1, epochs // 2)
    s_max = float(np.linalg.norm(A, 2))
    lr = 1.0 / (s_max * s_max)
    x = np.zeros(n)
    for _ in range(iters):
        grad = A.T @ (A @ x - b)
        x = x - lr * grad
    return float(np.linalg.norm(x - x_star) / np.linalg.norm(x_star))


def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    dm = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    if abs(dm) < 1e-9 or sd < 1e-12:
        return dm, 0.0
    return dm, float(dm / (sd / math.sqrt(len(d))))


def run_experiment():
    m, n, epochs = 140, 24, 16
    methods = ["rk", "ck", "cgls_rn", "cgls", "gd"]
    reg_cfg = {
        "hetero_coherent": {"kappa": 6.0, "hetero": True, "rk_offset": 5000},
        "ill_conditioned_uniform": {"kappa": 80.0, "hetero": False, "rk_offset": 6000},
    }
    raw = {r: {k: [] for k in methods} for r in reg_cfg}
    censored = {r: {k: 0 for k in methods} for r in reg_cfg}

    for seed in SEEDS:
        for reg, cfg in reg_cfg.items():
            rng = np.random.default_rng(seed + (0 if reg == "hetero_coherent" else 1000))
            A, b, x_star = make_system(rng, m, n, cfg["kappa"], cfg["hetero"])
            errs = {
                "rk": randomized_kaczmarz(A, b, x_star, epochs, np.random.default_rng(seed + cfg["rk_offset"])),
                "ck": cyclic_kaczmarz(A, b, x_star, epochs),
                "cgls_rn": cgls_solver(A, b, x_star, epochs, row_normalize=True),
                "cgls": cgls_solver(A, b, x_star, epochs, row_normalize=False),
                "gd": gd_solver(A, b, x_star, epochs),
            }
            for k, e in errs.items():
                if e <= FLOOR:
                    censored[reg][k] += 1
                raw[reg][k].append(math.log10(max(e, FLOOR)))

    stats = {}
    for reg in reg_cfg:
        stats[reg] = {
            "means": {k: round(float(np.mean(raw[reg][k])), 4) for k in methods},
            "stds": {k: round(float(np.std(raw[reg][k], ddof=1)), 4) for k in methods},
            "censored": censored[reg],
            "paired_vs_rk": {},
        }
        for b in ("ck", "cgls_rn", "cgls", "gd"):
            dm, tv = paired_t(raw[reg]["rk"], raw[reg][b])
            stats[reg]["paired_vs_rk"][b] = {
                "diff_mean": round(dm, 4),
                "t_stat": round(tv, 4),
                "rk_beats": (dm < -1e-3 and tv < -T_CRIT),
                "rk_loses": (dm > 1e-3 and tv > T_CRIT),
            }

    baselines = ("ck", "cgls_rn", "cgls", "gd")
    r1_all = all(stats["hetero_coherent"]["paired_vs_rk"][b]["rk_beats"] for b in baselines)
    r2_all = all(stats["ill_conditioned_uniform"]["paired_vs_rk"][b]["rk_beats"] for b in baselines)
    rk_beats_ck_any = any(stats[r]["paired_vs_rk"]["ck"]["rk_beats"] for r in reg_cfg)
    if r1_all and r2_all:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif r1_all or r2_all:
        verdict, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif rk_beats_ck_any:
        verdict, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict, verdict_en = "已否证", "REFUTED"

    out = {"m": m, "n": n, "epochs": epochs, "seeds": SEEDS, "t_crit_df11": T_CRIT, "verdict": verdict, "verdict_en": verdict_en, "regimes": stats}
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.7), dpi=150)
    labels = ["Rand Kaczmarz", "Cyclic Kaczmarz", "RowNorm CGLS", "Raw CGLS", "Batch GD"]
    colors = ["#2563eb", "#f59e0b", "#059669", "#34d399", "#ef4444"]
    titles = ["Regime 1: Coherent Hetero-Norm (kappa=6)", "Regime 2: Uniform Ill-Conditioned (kappa=80)"]
    for ax, reg, title in zip(axes, ("hetero_coherent", "ill_conditioned_uniform"), titles):
        means = [stats[reg]["means"][k] for k in methods]
        stds = [stats[reg]["stds"][k] for k in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=5, color=colors, alpha=0.88, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean log10(rel_err)  (lower is better)")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="x", rotation=14)
        for bar, val in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, val - 0.14 if val < -0.5 else val + 0.08,
                    f"{val:.2f}", ha="center", va="top" if val < -0.5 else "bottom", fontsize=8.3, fontweight="bold")
    fig.suptitle(f"P12 Kaczmarz Benchmark V3 (m={m}, n={n}, {epochs} Epochs, 12 Seeds) — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P12 V3 DONE | Verdict={verdict} ({verdict_en})")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_experiment()
