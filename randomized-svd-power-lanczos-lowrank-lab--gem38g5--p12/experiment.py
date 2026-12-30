#!/usr/bin/env python3
"""Batch 38 P12: Noisy Low-Rank Matrix Recovery (Randomized SVD q=2 vs q=0 vs Subspace Iter vs Exact SVD)."""
import argparse, json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3801, 3813))
T_CRIT = 2.201

def exact_trunc_svd(A, k):
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    return (U[:, :k] * s[:k]) @ Vt[:k, :]

def rand_svd(A, k, p_over=8, q=0, rng=None):
    n = A.shape[1]
    Omega = rng.standard_normal((n, k + p_over))
    Y = A @ Omega
    Q, _ = np.linalg.qr(Y)
    for _ in range(q):
        Z, _ = np.linalg.qr(A.T @ Q)
        Q, _ = np.linalg.qr(A @ Z)
    B = Q.T @ A
    Ub, s, Vt = np.linalg.svd(B, full_matrices=False)
    U = Q @ Ub[:, :k]
    return (U * s[:k]) @ Vt[:k, :]

def subspace_iter(A, k, iters=3, rng=None):
    n = A.shape[1]
    Q, _ = np.linalg.qr(rng.standard_normal((n, k)))
    for _ in range(iters):
        Y = A @ Q
        P, _ = np.linalg.qr(Y)
        Q, _ = np.linalg.qr(A.T @ P)
    B = P.T @ A
    Ub, s, Vt = np.linalg.svd(B, full_matrices=False)
    return ((P @ Ub[:, :k]) * s[:k]) @ Vt[:k, :]

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return (0.0 if sd < 1e-12 else float(np.mean(d) / (sd / math.sqrt(len(d))))), float(np.mean(d))

def self_test():
    rng = np.random.default_rng(1)
    M = rng.standard_normal((40, 4)) @ rng.standard_normal((4, 30))
    A_hat = rand_svd(M, 4, p_over=4, q=1, rng=rng)
    assert np.linalg.norm(M - A_hat) / np.linalg.norm(M) < 1e-10
    print("[PASS] P12 Randomized SVD self-test")

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["RandSVD-q0", "SubspaceIter-3", "RandSVD-q2", "Exact-SVD"]
    errs = {m: [] for m in methods}
    times_ms = {m: [] for m in methods}
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        m, n, k = 180, 140, 6
        U0, _ = np.linalg.qr(rng.standard_normal((m, k)))
        V0, _ = np.linalg.qr(rng.standard_normal((n, k)))
        sig = np.array([32.0, 25.0, 20.0, 16.0, 13.0, 10.0])
        M_clean = (U0 * sig) @ V0.T
        A = M_clean + rng.normal(0.0, 0.35, size=(m, n))
        norm_clean = np.linalg.norm(M_clean)

        for name, fn in [
            ("RandSVD-q0", lambda: rand_svd(A, k, p_over=8, q=0, rng=np.random.default_rng(seed + 100))),
            ("SubspaceIter-3", lambda: subspace_iter(A, k, iters=3, rng=np.random.default_rng(seed + 200))),
            ("RandSVD-q2", lambda: rand_svd(A, k, p_over=8, q=2, rng=np.random.default_rng(seed + 300))),
            ("Exact-SVD", lambda: exact_trunc_svd(A, k)),
        ]:
            t0 = time.perf_counter()
            A_hat = fn()
            dt = (time.perf_counter() - t0) * 1000.0
            errs[name].append(float(np.linalg.norm(A_hat - M_clean) / norm_clean))
            times_ms[name].append(dt)

    t_q2_q0, d_q2_q0 = paired_t(errs["RandSVD-q2"], errs["RandSVD-q0"])
    t_q2_si, d_q2_si = paired_t(errs["RandSVD-q2"], errs["SubspaceIter-3"])
    t_q2_ex_time, d_q2_ex_time = paired_t(times_ms["RandSVD-q2"], times_ms["Exact-SVD"])
    gap_to_exact = float(np.mean(errs["RandSVD-q2"]) - np.mean(errs["Exact-SVD"]))

    # H1: RandSVD-q2 beats RandSVD-q0 significantly in recovery error, stays within 0.01 of Exact-SVD, and is faster than Exact-SVD
    if t_q2_q0 < -T_CRIT and gap_to_exact < 0.01 and t_q2_ex_time < -T_CRIT:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif t_q2_q0 < -T_CRIT and gap_to_exact < 0.01:
        verdict, verdict_en = "有条件成立", "CONDITIONAL"
    else:
        verdict, verdict_en = "已否证", "FALSIFIED"

    summary = {
        "batch_id": "20261231-gem-38g5",
        "slot": "P12",
        "seeds": SEEDS,
        "mean_rel_recovery_err": {m: round(float(np.mean(errs[m])), 5) for m in methods},
        "std_rel_recovery_err": {m: round(float(np.std(errs[m], ddof=1)), 5) for m in methods},
        "mean_runtime_ms": {m: round(float(np.mean(times_ms[m])), 3) for m in methods},
        "paired_t": {
            "RandSVD_q2_vs_q0_err": {"t": round(t_q2_q0, 3), "mean_diff": round(d_q2_q0, 5)},
            "RandSVD_q2_vs_Subspace_err": {"t": round(t_q2_si, 3), "mean_diff": round(d_q2_si, 5)},
            "RandSVD_q2_vs_Exact_time_ms": {"t": round(t_q2_ex_time, 3), "mean_diff": round(d_q2_ex_time, 3)},
        },
        "gap_to_exact_err": round(gap_to_exact, 5),
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=130)
    colors = ["#6e7681", "#ffa657", "#3fb950", "#58a6ff"]
    for ax, data, title, fmt in [
        (axes[0], errs, "Relative Recovery Error (lower=better)", "{:.4f}"),
        (axes[1], times_ms, "Runtime (ms, lower=better)", "{:.2f}"),
    ]:
        ms = [np.mean(data[m]) for m in methods]
        ss = [np.std(data[m], ddof=1) for m in methods]
        bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
        top = max(m + s for m, s in zip(ms, ss))
        ax.set_ylim(0, top * 1.26)
        for b_bar, val, err in zip(bars, ms, ss):
            ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top * 0.035, fmt.format(val), ha="center", va="bottom", fontsize=8.5)
        ax.set_title(title, fontsize=10)
        ax.tick_params(axis="x", labelsize=8.5)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle(f"P12 Noisy Low-Rank SVD Recovery (Verdict: {verdict_en})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test: self_test()
    else: run_benchmark()
