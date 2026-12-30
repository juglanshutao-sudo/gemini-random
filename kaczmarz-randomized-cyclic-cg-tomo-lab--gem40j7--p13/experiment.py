#!/usr/bin/env python3
"""
Batch 40 - P13 (Exploratory R&D, V3 Revised):
Overdetermined Linear System Solvers (m=240, n=40):
Randomized Kaczmarz vs Cyclic Kaczmarz vs Block Kaczmarz vs CGLS (Conjugate Gradient Least Squares)
on Coherent Angle-Sorted Systems and Shuffled Isotropic Systems.
V3 fixes: adds CGLS (matching slug 'cg'), zero-norm guards, convergence deadband 1e-12, and log10 y-axis plots.
"""
import argparse
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4001, 4013))  # 12 seeds, df=11, t_crit=2.201
T_CRIT_DF11 = 2.201


def paired_ttest(a, b, tol=1e-12):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if abs(mean_d) < tol and sd_d < tol:
        return mean_d, sd_d, 0.0, False
    if sd_d == 0.0:
        t_val = 0.0 if mean_d == 0.0 else math.copysign(999.0, mean_d)
    else:
        t_val = mean_d / (sd_d / math.sqrt(n))
    return mean_d, sd_d, float(t_val), abs(t_val) > T_CRIT_DF11


def make_system(seed, m=240, n=40, coherent=True):
    rng = np.random.default_rng(seed)
    x_true = rng.normal(0.0, 1.0, size=n)
    if coherent:
        raw = rng.normal(0.0, 1.0, size=(m, n))
        A = np.zeros_like(raw)
        A[0] = raw[0]
        for i in range(1, m):
            A[i] = 0.92 * A[i - 1] + 0.39 * raw[i]
        scales = np.exp(rng.uniform(0.0, 1.8, size=m))
        A = A * scales[:, None]
    else:
        A = rng.normal(0.0, 1.0, size=(m, n))
    b = A @ x_true
    return A, b, x_true


def randomized_kaczmarz(A, b, n_steps, rng):
    m, n = A.shape
    row_norms2 = np.maximum(np.sum(A ** 2, axis=1), 1e-18)
    probs = row_norms2 / np.sum(row_norms2)
    cdf = np.cumsum(probs)
    cdf[-1] = 1.0
    x = np.zeros(n, dtype=float)
    idxs = np.searchsorted(cdf, rng.random(n_steps))
    for idx in idxs:
        ai = A[idx]
        resid = b[idx] - float(np.dot(ai, x))
        x += (resid / row_norms2[idx]) * ai
    return x


def cyclic_kaczmarz(A, b, n_steps):
    m, n = A.shape
    row_norms2 = np.maximum(np.sum(A ** 2, axis=1), 1e-18)
    x = np.zeros(n, dtype=float)
    for k in range(n_steps):
        idx = k % m
        ai = A[idx]
        resid = b[idx] - float(np.dot(ai, x))
        x += (resid / row_norms2[idx]) * ai
    return x


def block_kaczmarz(A, b, n_steps, rng, block_size=8):
    m, n = A.shape
    n_blocks = n_steps // block_size  # Equalized row touches
    x = np.zeros(n, dtype=float)
    for _ in range(n_blocks):
        idxs = rng.choice(m, size=block_size, replace=False)
        Ab = A[idxs]
        bb = b[idxs]
        delta, _, _, _ = np.linalg.lstsq(Ab, bb - Ab @ x, rcond=None)
        x += delta
    return x


def cgls_solver(A, b, n_iters=15):
    """Conjugate Gradient for Least Squares (Hestenes-Stiefel / Björck).
    1 CGLS iteration = 1 matvec A*p + 1 matvec A^T*r = 2 epochs of matrix-element touches."""
    m, n = A.shape
    x = np.zeros(n, dtype=float)
    r = b.copy()
    s = A.T @ r
    p = s.copy()
    gamma = float(np.dot(s, s))
    for _ in range(n_iters):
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
    return x


def evaluate_regime(coherent, n_epochs=15):
    m, n = 240, 40
    n_steps = m * n_epochs  # 3600 row touches
    n_cg_iters = max(1, n_epochs // 2)  # 7 CGLS iters = 14 matvec epochs (<= 15 epochs FLOPs)
    methods = ["Rand_Kaczmarz", "Cyclic_Kaczmarz", "Block_Kaczmarz", "CGLS"]
    errs = {k: [] for k in methods}
    times_ms = {k: [] for k in methods}

    for seed in SEEDS:
        A, b, x_true = make_system(seed, m=m, n=n, coherent=coherent)
        x_norm = float(np.linalg.norm(x_true))

        for name, fn in [
            ("Rand_Kaczmarz", lambda: randomized_kaczmarz(A, b, n_steps, np.random.default_rng(seed + 100))),
            ("Cyclic_Kaczmarz", lambda: cyclic_kaczmarz(A, b, n_steps)),
            ("Block_Kaczmarz", lambda: block_kaczmarz(A, b, n_steps, np.random.default_rng(seed + 200), block_size=8)),
            ("CGLS", lambda: cgls_solver(A, b, n_iters=n_cg_iters)),
        ]:
            t0 = time.perf_counter()
            x_hat = fn()
            dt = (time.perf_counter() - t0) * 1000.0
            rel_err = float(np.linalg.norm(x_hat - x_true) / x_norm)
            errs[name].append(rel_err)
            times_ms[name].append(dt)

    summary = {}
    for k in methods:
        summary[k] = {
            "rel_err_mean": float(np.mean(errs[k])),
            "rel_err_std": float(np.std(errs[k], ddof=1)),
            "runtime_ms_mean": float(np.mean(times_ms[k])),
            "per_seed_err": [float(v) for v in errs[k]],
        }
    tests = {}
    for base in ["Cyclic_Kaczmarz", "Block_Kaczmarz", "CGLS"]:
        md, sd, tv, sig = paired_ttest(errs["Rand_Kaczmarz"], errs[base], tol=1e-12)
        tests[f"Rand_Kaczmarz_vs_{base}"] = {
            "mean_diff": md,
            "sd_diff": sd,
            "t_stat": tv,
            "significant_better": bool(sig and md < 0),
        }
    return summary, tests


def self_test():
    A, b, x_true = make_system(4001, m=100, n=10, coherent=False)
    x_rk = randomized_kaczmarz(A, b, 1500, np.random.default_rng(99))
    x_cg = cgls_solver(A, b, n_iters=20)
    err_rk = float(np.linalg.norm(x_rk - x_true) / np.linalg.norm(x_true))
    err_cg = float(np.linalg.norm(x_cg - x_true) / np.linalg.norm(x_true))
    assert err_rk < 1e-3 and err_cg < 1e-8, f"Convergence failed: rk={err_rk}, cg={err_cg}"
    print(f"SELF-TEST PASS: RK (rel_err={err_rk:.2e}) and CGLS (rel_err={err_cg:.2e}) verified.")


def run_benchmark(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sum_coh, tests_coh = evaluate_regime(coherent=True, n_epochs=15)
    sum_iso, tests_iso = evaluate_regime(coherent=False, n_epochs=15)

    beats_cyclic_coh = tests_coh["Rand_Kaczmarz_vs_Cyclic_Kaczmarz"]["significant_better"]
    all_sig_coh = all(v["significant_better"] for v in tests_coh.values())
    all_sig_iso = all(v["significant_better"] for v in tests_iso.values())

    if all_sig_coh and all_sig_iso:
        verdict_cn = "成立"
        verdict_en = "SUPPORTED"
    elif all_sig_coh:
        verdict_cn = "有条件成立"
        verdict_en = "CONDITIONALLY SUPPORTED"
    elif beats_cyclic_coh:
        verdict_cn = "部分成立"
        verdict_en = "PARTIALLY SUPPORTED"
    else:
        verdict_cn = "已否证"
        verdict_en = "FALSIFIED"

    results = {
        "project": "kaczmarz-randomized-cyclic-cg-tomo-lab--gem40j7--p13",
        "seeds": SEEDS,
        "shape": [240, 40],
        "epochs": 15,
        "cgls_iters": 7,
        "t_crit_df11": T_CRIT_DF11,
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "regime_coherent": {"summary": sum_coh, "paired_tests": tests_coh},
        "regime_isotropic": {"summary": sum_iso, "paired_tests": tests_iso},
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    methods = ["Rand_Kaczmarz", "Cyclic_Kaczmarz", "Block_Kaczmarz", "CGLS"]
    labels = ["Randomized\nKaczmarz", "Cyclic\nKaczmarz", "Block\nKaczmarz (b=8)", "CGLS\n(7 iters)"]
    colors = ["#2563eb", "#dc2626", "#059669", "#7c3aed"]

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.9), dpi=140)
    for ax, (title, summ) in zip(
        axes,
        [
            ("Coherent Angle-Sorted Rows (Primary)", sum_coh),
            ("Isotropic Gaussian Rows (Control)", sum_iso),
        ],
    ):
        means = [max(summ[m]["rel_err_mean"], 1e-16) for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, means, color=colors, alpha=0.9, edgecolor="#1e293b", linewidth=0.8)
        ax.set_yscale("log")
        ymin = min(means) * 0.2
        ymax = max(means) * 25.0
        ax.set_ylim(max(ymin, 1e-17), max(ymax, 1.0))
        for bar, m_val, meth in zip(bars, means, methods):
            rt = summ[meth]["runtime_ms_mean"]
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                m_val * 1.6,
                f"{m_val:.1e}\n({rt:.1f}ms)",
                ha="center",
                va="bottom",
                fontsize=8.3,
                color="#0f172a",
            )
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel("Relative Error ||x - x*|| / ||x*|| (log scale)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", which="both", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P13 Row-Action & CGLS Linear Solvers (12 Seeds, 240x40, 15 Epochs) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)

    print(f"P13 V3 Verdict: {verdict_cn} ({verdict_en})")
    for reg_name, summ, tst in [("Coherent", sum_coh, tests_coh), ("Isotropic", sum_iso, tests_iso)]:
        print(f"  [{reg_name}]")
        for m in methods:
            print(f"    {m:16s}: RelErr={summ[m]['rel_err_mean']:.3e} +/- {summ[m]['rel_err_std']:.2e}, {summ[m]['runtime_ms_mean']:.2f}ms")
        for k, v in tst.items():
            print(f"    t-test {k}: diff={v['mean_diff']:+.3e}, t={v['t_stat']:+.2f}, sig={v['significant_better']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
        run_benchmark(args.out_dir)
