#!/usr/bin/env python3
"""Exploratory R&D Lab (P15, V3): Cyclic Jacobi vs Householder-Tridiagonalized
Wilkinson-Shifted QR, Tridiagonal Unshifted QR, and Deflated Power Iteration.

Evaluates 12 fixed seeds (4701..4712) on n=14 real symmetric matrices across two regimes:
1. well_separated: linearly separated eigenvalues in [1, 12] + jitter.
2. clustered_spectrum: tightly clustered eigenvalue pairs (gap ~ 0.02).
Both QR baselines first perform exact symmetric Householder tridiagonalization
(cost (4/3)n^3), followed by tridiagonal QR steps. Cyclic Jacobi runs 4 full sweeps
(~16 n^3 flops) to compare fairly against tridiagonal QR (36 steps) and Deflated Power.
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
FLOOR = 1e-14


def make_sym_matrix(rng, n: int, clustered: bool):
    q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    if not clustered:
        eigs = np.linspace(1.0, 12.0, n) + rng.uniform(-0.15, 0.15, size=n)
    else:
        base = np.array([1.0, 1.02, 3.0, 3.02, 5.0, 5.02, 7.0, 7.02, 9.0, 9.02, 11.0, 11.02, 13.0, 13.02])[:n]
        eigs = base + rng.uniform(-0.003, 0.003, size=n)
    A = (q * eigs) @ q.T
    A = 0.5 * (A + A.T)
    ref = np.sort(np.linalg.eigvalsh(A))
    return A, ref


def householder_tridiag(A):
    """Reduce real symmetric matrix A to symmetric tridiagonal form T via Householder reflections."""
    T = A.copy()
    n = T.shape[0]
    for k in range(n - 2):
        x = T[k + 1:, k].copy()
        norm_x = float(np.linalg.norm(x))
        if norm_x < 1e-15:
            continue
        sgn = 1.0 if x[0] >= 0.0 else -1.0
        v = x.copy()
        v[0] += sgn * norm_x
        v /= np.linalg.norm(v)
        # Symmetric similarity update T[k+1:, k+1:] <- (I - 2vv^T) T_sub (I - 2vv^T)
        sub = T[k + 1:, k + 1:]
        p = 2.0 * (sub @ v)
        w = p - float(np.dot(p, v)) * v
        T[k + 1:, k + 1:] = sub - np.outer(v, w) - np.outer(w, v)
        T[k + 1, k] = -sgn * norm_x
        T[k, k + 1] = -sgn * norm_x
        T[k + 2:, k] = 0.0
        T[k, k + 2:] = 0.0
    return 0.5 * (T + T.T)


def cyclic_jacobi(A, sweeps: int = 4):
    B = A.copy()
    n = B.shape[0]
    for _ in range(sweeps):
        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = B[p, q]
                if abs(apq) < 1e-15:
                    continue
                tau = (B[q, q] - B[p, p]) / (2.0 * apq)
                t = (1.0 / (tau + math.sqrt(1.0 + tau * tau))) if tau >= 0 else (-1.0 / (-tau + math.sqrt(1.0 + tau * tau)))
                c = 1.0 / math.sqrt(1.0 + t * t)
                s = t * c
                bp = B[:, p].copy()
                bq = B[:, q].copy()
                B[:, p] = c * bp - s * bq
                B[:, q] = s * bp + c * bq
                rp = B[p, :].copy()
                rq = B[q, :].copy()
                B[p, :] = c * rp - s * rq
                B[q, :] = s * rp + c * rq
                B[p, q] = 0.0
                B[q, p] = 0.0
    return np.sort(np.diag(B))


def qr_unshifted_tridiag(A, iters: int = 36):
    T = householder_tridiag(A)
    for _ in range(iters):
        Q, R = np.linalg.qr(T)
        T = R @ Q
    return np.sort(np.diag(T))


def qr_wilkinson_tridiag(A, iters: int = 36):
    """Householder tridiagonalization + Wilkinson-shifted QR with deflation."""
    T = householder_tridiag(A)
    n = T.shape[0]
    found = []
    m = n
    steps = 0
    while m > 1 and steps < iters:
        steps += 1
        d = 0.5 * (T[m - 2, m - 2] - T[m - 1, m - 1])
        b = T[m - 1, m - 2]
        sgn = 1.0 if d >= 0.0 else -1.0
        mu = T[m - 1, m - 1] - (b * b) / (d + sgn * math.hypot(d, b)) if (abs(d) + abs(b)) > 1e-15 else T[m - 1, m - 1]
        Q, R = np.linalg.qr(T[:m, :m] - mu * np.eye(m))
        T[:m, :m] = R @ Q + mu * np.eye(m)
        while m > 1 and abs(T[m - 1, m - 2]) < 1e-12 * (abs(T[m - 2, m - 2]) + abs(T[m - 1, m - 1]) + 1.0):
            found.append(float(T[m - 1, m - 1]))
            m -= 1
    rem = list(np.diag(T[:m, :m]))
    return np.sort(np.array(found + rem, dtype=float))


def deflated_power_iter(A, iters_per_vec: int = 16, seed: int = 0):
    rng = np.random.default_rng(seed)
    B = A.copy()
    n = B.shape[0]
    eigs = []
    for _ in range(n):
        v = rng.standard_normal(n)
        v /= np.linalg.norm(v)
        for _ in range(iters_per_vec):
            w = B @ v
            nw = np.linalg.norm(w)
            if nw < 1e-15:
                break
            v = w / nw
        lam = float(v @ (B @ v))
        eigs.append(lam)
        B = B - lam * np.outer(v, v)
    return np.sort(np.array(eigs, dtype=float))


def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    dm = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    if abs(dm) < 1e-9 or sd < 1e-12:
        return dm, 0.0
    return dm, float(dm / (sd / math.sqrt(len(d))))


def run_experiment():
    n = 14
    methods = ["jacobi", "qr_wilk", "qr_unshift", "power"]
    regimes = ("well_separated", "clustered_spectrum")
    raw = {r: {m: [] for m in methods} for r in regimes}
    censored = {r: {m: 0 for m in methods} for r in regimes}

    for seed in SEEDS:
        for reg, clustered in (("well_separated", False), ("clustered_spectrum", True)):
            rng = np.random.default_rng(seed + (0 if not clustered else 1000))
            A, ref = make_sym_matrix(rng, n, clustered)
            preds = {
                "jacobi": cyclic_jacobi(A, sweeps=4),
                "qr_wilk": qr_wilkinson_tridiag(A, iters=36),
                "qr_unshift": qr_unshifted_tridiag(A, iters=36),
                "power": deflated_power_iter(A, iters_per_vec=16, seed=seed + (3000 if not clustered else 4000)),
            }
            for m, est in preds.items():
                err = float(np.max(np.abs(est - ref)))
                if err <= FLOOR:
                    censored[reg][m] += 1
                raw[reg][m].append(math.log10(max(err, FLOOR)))

    stats = {}
    for reg in regimes:
        stats[reg] = {
            "means": {m: round(float(np.mean(raw[reg][m])), 4) for m in methods},
            "stds": {m: round(float(np.std(raw[reg][m], ddof=1)), 4) for m in methods},
            "censored": censored[reg],
            "paired_vs_jacobi": {},
        }
        for b in ("qr_wilk", "qr_unshift", "power"):
            dm, tv = paired_t(raw[reg]["jacobi"], raw[reg][b])
            stats[reg]["paired_vs_jacobi"][b] = {
                "diff_mean": round(dm, 4),
                "t_stat": round(tv, 4),
                "jacobi_beats": (dm < -1e-3 and tv < -T_CRIT),
                "jacobi_loses": (dm > 1e-3 and tv > T_CRIT),
            }

    r1_all = all(stats["well_separated"]["paired_vs_jacobi"][b]["jacobi_beats"] for b in ("qr_wilk", "qr_unshift", "power"))
    r2_all = all(stats["clustered_spectrum"]["paired_vs_jacobi"][b]["jacobi_beats"] for b in ("qr_wilk", "qr_unshift", "power"))
    beats_unshifted_and_power = all(
        stats[r]["paired_vs_jacobi"]["qr_unshift"]["jacobi_beats"] and stats[r]["paired_vs_jacobi"]["power"]["jacobi_beats"]
        for r in regimes
    )
    if r1_all and r2_all:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif r1_all or r2_all:
        verdict, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif beats_unshifted_and_power:
        verdict, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict, verdict_en = "已否证", "REFUTED"

    out = {"n": n, "jacobi_sweeps": 4, "qr_iters": 36, "seeds": SEEDS, "t_crit_df11": T_CRIT, "verdict": verdict, "verdict_en": verdict_en, "regimes": stats}
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["Cyclic Jacobi (4sw)", "Tridiag Wilk QR", "Tridiag Unshift QR", "Deflated Power"]
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    titles = ["Regime 1: Well-Separated Spectrum (n=14)", "Regime 2: Clustered Spectrum (n=14)"]
    for ax, reg, title in zip(axes, regimes, titles):
        means = [stats[reg]["means"][m] for m in methods]
        stds = [stats[reg]["stds"][m] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=5, color=colors, alpha=0.88, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean log10(max_eig_err)  (lower is better)")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="x", rotation=12)
        for bar, val in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, val - 0.3 if val < -1.0 else val + 0.1,
                    f"{val:.2f}", ha="center", va="top" if val < -1.0 else "bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle(f"P15 Symmetric Eigenvalue Benchmark V3 (n={n}, Tridiag QR, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P15 V3 DONE | Verdict={verdict} ({verdict_en})")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_experiment()
