#!/usr/bin/env python3
"""
Exploratory R&D Lab (Batch 20 P12 — V3 Fair-Baseline Hardened):
Symmetric Eigenvalue Iteration Solvers — Power Iteration (cached matvec) vs
Shifted Inverse Iteration (one-time LU factorization) vs Rayleigh Quotient Iteration (RQI)
across Controlled Spectral Gap Regimes, plus Cold-Start Basin-of-Attraction Diagnostic.
"""
import argparse
import json
import random
import statistics
import time
from pathlib import Path

import numpy as np
from scipy.linalg import lu_factor, lu_solve
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {
    "成立": "Supported",
    "有条件成立": "Conditionally Supported",
    "部分成立": "Partially Supported",
    "已否证": "Falsified",
}


def make_symmetric_matrix(n, gap, seed):
    """Construct symmetric N x N matrix with lambda_1 = 1.0, lambda_2 = 1.0 - gap, rest in [-0.65, 0.65]."""
    rng = np.random.default_rng(seed)
    M = rng.standard_normal((n, n))
    Q, _ = np.linalg.qr(M)
    eigs = np.linspace(-0.65, 0.65, n)
    eigs[-1] = 1.0
    eigs[-2] = 1.0 - gap
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    return A, 1.0, Q[:, -1]


def power_iteration(A, q0, tol=1e-10, max_iter=3500):
    """V3 Fair Baseline: exactly 1 matvec (Aq = A @ q) per iteration."""
    q = q0 / np.linalg.norm(q0)
    Aq = A @ q
    lam = float(q @ Aq)
    for k in range(1, max_iter + 1):
        norm_Aq = np.linalg.norm(Aq)
        q = Aq / norm_Aq
        Aq = A @ q
        lam = float(q @ Aq)
        res = float(np.linalg.norm(Aq - lam * q))
        if res < tol:
            return lam, k, res, True
    return lam, max_iter, float(np.linalg.norm(Aq - lam * q)), False


def shifted_inverse_iteration(A, q0, mu, tol=1e-10, max_iter=500):
    """V3 Fair Baseline: factor (A - mu*I) ONCE via LU, then O(N^2) triangular solves."""
    n = A.shape[0]
    lu, piv = lu_factor(A - mu * np.eye(n))
    q = q0 / np.linalg.norm(q0)
    lam = float(q @ (A @ q))
    for k in range(1, max_iter + 1):
        z = lu_solve((lu, piv), q)
        q = z / np.linalg.norm(z)
        Aq = A @ q
        lam = float(q @ Aq)
        res = float(np.linalg.norm(Aq - lam * q))
        if res < tol:
            return lam, k, res, True
    return lam, max_iter, float(np.linalg.norm(A @ q - lam * q)), False


def rayleigh_quotient_iteration(A, q0, tol=1e-10, max_iter=80):
    n = A.shape[0]
    I = np.eye(n)
    q = q0 / np.linalg.norm(q0)
    Aq = A @ q
    lam = float(q @ Aq)
    for k in range(1, max_iter + 1):
        B = A - lam * I
        try:
            z = np.linalg.solve(B, q)
        except np.linalg.LinAlgError:
            return lam, k, float(np.linalg.norm(Aq - lam * q)), True
        norm_z = np.linalg.norm(z)
        if norm_z == 0.0:
            break
        q = z / norm_z
        Aq = A @ q
        lam = float(q @ Aq)
        res = float(np.linalg.norm(Aq - lam * q))
        if res < tol:
            return lam, k, res, True
    return lam, max_iter, float(np.linalg.norm(Aq - lam * q)), False


def self_test():
    A, true_lam, v1 = make_symmetric_matrix(40, 0.15, 7)
    rng = np.random.default_rng(99)
    noise = rng.standard_normal(40)
    noise /= np.linalg.norm(noise)
    q0 = v1 + 0.25 * noise
    l1, k1, r1, c1 = power_iteration(A, q0, tol=1e-10)
    l2, k2, r2, c2 = shifted_inverse_iteration(A, q0, mu=1.02, tol=1e-10)
    l3, k3, r3, c3 = rayleigh_quotient_iteration(A, q0, tol=1e-10)
    assert c1 and c2 and c3
    assert abs(l1 - true_lam) < 1e-8 and abs(l2 - true_lam) < 1e-8 and abs(l3 - true_lam) < 1e-8
    print(json.dumps({"self_test": "PASS", "iters": {"power": k1, "inv": k2, "rqi": k3}}))


def _iqr(xs):
    q = statistics.quantiles(xs, n=4)
    return round(q[2] - q[0], 3)


def run_benchmark(out_dir: Path):
    seeds = list(range(201, 213))  # 12 seeds
    n = 120
    regimes = [
        ("wide_gap_0.25", 0.25),
        ("medium_gap_0.05", 0.05),
        ("clustered_0.005", 0.005),
    ]
    summary = {}
    raw_ms = {}
    for name, gap in regimes:
        p_it, p_ms, p_conv = [], [], 0
        i_it, i_ms, i_conv = [], [], 0
        r_it, r_ms, r_conv, r_target_hit = [], [], 0, 0
        r_cold_target_hit = 0

        for s in seeds:
            A, true_lam, v1 = make_symmetric_matrix(n, gap, s)
            rng = np.random.default_rng(s + 1000)
            noise = rng.standard_normal(n)
            noise /= np.linalg.norm(noise)
            q0 = v1 + 0.35 * noise
            q0 /= np.linalg.norm(q0)

            # Randomize execution order per seed
            order = ["power", "inv", "rqi"]
            random.Random(s + int(gap * 10000)).shuffle(order)
            for alg in order:
                t0 = time.perf_counter()
                if alg == "power":
                    lp, kp, rp, cp = power_iteration(A, q0, tol=1e-10, max_iter=3500)
                    p_ms.append((time.perf_counter() - t0) * 1000.0)
                    p_it.append(kp)
                    if cp:
                        p_conv += 1
                elif alg == "inv":
                    li, ki, ri, ci = shifted_inverse_iteration(A, q0, mu=1.01, tol=1e-10, max_iter=500)
                    i_ms.append((time.perf_counter() - t0) * 1000.0)
                    i_it.append(ki)
                    if ci:
                        i_conv += 1
                else:
                    lr, kr, rr, cr = rayleigh_quotient_iteration(A, q0, tol=1e-10, max_iter=60)
                    r_ms.append((time.perf_counter() - t0) * 1000.0)
                    r_it.append(kr)
                    if cr:
                        r_conv += 1
                    if abs(lr - true_lam) < 1e-6:
                        r_target_hit += 1

            # Cold-start RQI diagnostic (honest basin-of-attraction check)
            q_cold = rng.standard_normal(n)
            q_cold /= np.linalg.norm(q_cold)
            lr_cold, _, _, _ = rayleigh_quotient_iteration(A, q_cold, tol=1e-10, max_iter=60)
            if abs(lr_cold - true_lam) < 1e-6:
                r_cold_target_hit += 1

        summary[name] = {
            "gap": gap,
            "power_median_iter": int(statistics.median(p_it)),
            "inv_median_iter": int(statistics.median(i_it)),
            "rqi_median_iter": int(statistics.median(r_it)),
            "power_median_ms": round(statistics.median(p_ms), 3),
            "power_iqr_ms": _iqr(p_ms),
            "inv_median_ms": round(statistics.median(i_ms), 3),
            "inv_iqr_ms": _iqr(i_ms),
            "rqi_median_ms": round(statistics.median(r_ms), 3),
            "rqi_iqr_ms": _iqr(r_ms),
            "power_conv_rate": f"{p_conv}/12",
            "inv_conv_rate": f"{i_conv}/12",
            "rqi_conv_rate": f"{r_conv}/12",
            "rqi_warm_target_lambda1_hits": r_target_hit,
            "rqi_cold_target_lambda1_hits": r_cold_target_hit,
        }
        raw_ms[name] = {
            "power": [round(x, 3) for x in p_ms],
            "inv": [round(x, 3) for x in i_ms],
            "rqi": [round(x, 3) for x in r_ms],
        }

    cl = summary["clustered_0.005"]
    wi = summary["wide_gap_0.25"]
    h1_pass = (cl["rqi_median_iter"] <= 10) and (cl["rqi_median_iter"] / max(cl["power_median_iter"], 1) <= 0.05)
    h2_pass = (cl["power_median_ms"] / max(cl["rqi_median_ms"], 1e-6) >= 2.0)
    h3_pass = (wi["power_median_ms"] <= wi["rqi_median_ms"])

    if h1_pass and h2_pass and h3_pass:
        verdict = "成立"
    elif h1_pass and (h2_pass or h3_pass):
        verdict = "有条件成立"
    elif h1_pass or h2_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Symmetric Eigenvalue Solvers (V3 Fair Baselines): Power (1 matvec/iter) vs Shifted Inverse (1x LU) vs RQI",
        "matrix_size": n,
        "seeds": seeds,
        "preregistered_hypotheses": {
            "H1": "On clustered spectrum (gap=0.005), RQI converges in <=10 median iterations and <=5% of Power Iteration steps.",
            "H2": "On clustered spectrum (gap=0.005), RQI beats Power Iteration by >=2.0x in median wall-clock time despite O(N^3) solves.",
            "H3": "On wide spectral gap (gap=0.25), O(N^2) Power Iteration matches or beats RQI in median wall-clock time.",
        },
        "checks": {"H1_pass": h1_pass, "H2_pass": h2_pass, "H3_pass": h3_pass},
        "verdict": verdict,
        "summary": summary,
        "raw_ms": raw_ms,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160)
    names = [r[0] for r in regimes]
    xlabels = ["Wide Gap\n(delta=0.25)", "Medium Gap\n(delta=0.05)", "Clustered\n(delta=0.005)"]
    x = np.arange(len(names))
    w = 0.25

    ax = axes[0]
    b1 = ax.bar(x - w, [summary[k]["power_median_iter"] for k in names], w, label="Power (1 matvec/iter)", color="#6366f1")
    b2 = ax.bar(x, [summary[k]["inv_median_iter"] for k in names], w, label="Shifted Inverse (1x LU)", color="#10b981")
    b3 = ax.bar(x + w, [summary[k]["rqi_median_iter"] for k in names], w, label="Rayleigh Quotient (RQI)", color="#f59e0b")
    ax.set_yscale("log")
    ax.set_ylabel("Median Iterations to Residual < 1e-10 (log)")
    ax.set_title("Iteration Count vs Spectral Gap (N=120)")
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8.5)
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{int(h)}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=8, xytext=(0, 3), textcoords="offset points")

    ax2 = axes[1]
    t1 = ax2.bar(x - w, [summary[k]["power_median_ms"] for k in names], w, label="Power (1 matvec/iter)", color="#6366f1")
    t2 = ax2.bar(x, [summary[k]["inv_median_ms"] for k in names], w, label="Shifted Inverse (1x LU)", color="#10b981")
    t3 = ax2.bar(x + w, [summary[k]["rqi_median_ms"] for k in names], w, label="Rayleigh Quotient (RQI)", color="#f59e0b")
    ax2.set_yscale("log")
    ax2.set_ylabel("Median Wall-Clock Time (ms, log)")
    ax2.set_title("Fair-Baseline Wall-Clock Crossover (12 Seeds)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=9)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)
    for bars in (t1, t2, t3):
        for bar in bars:
            h = bar.get_height()
            ax2.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=7.5, xytext=(0, 3), textcoords="offset points")

    fig.suptitle(f"Symmetric Eigenvalue Iteration Lab (V3) — Verdict: {EN_VERDICT.get(verdict, verdict)}", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps({"verdict": verdict, "checks": results["checks"], "summary": summary}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)


if __name__ == "__main__":
    main()
