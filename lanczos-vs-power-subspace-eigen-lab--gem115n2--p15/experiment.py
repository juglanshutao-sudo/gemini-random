#!/usr/bin/env python3
"""P15 Exploratory Lab: Lanczos Tridiagonalization vs Power / Subspace / Rayleigh Quotient Iteration (12 seeds)."""
import json, math, statistics, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT = 2.201  # df=11, two-tailed alpha=0.05
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

TOL = 1e-8

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    t_val = mean_d / (sd_d / math.sqrt(n)) if sd_d > 1e-12 else (999.0 if mean_d > 1e-12 else -999.0 if mean_d < -1e-12 else 0.0)
    return mean_d, sd_d, t_val

def make_clustered_spd(seed, n=80):
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    gap = rng.uniform(0.03, 0.07)
    eigs = np.concatenate([[10.0, 10.0 - gap, 10.0 - 2.2 * gap], np.linspace(8.8, 1.0, n - 3)])
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    return A, 10.0

def run_power(A, x0, max_it=600):
    v = x0 / np.linalg.norm(x0)
    matvecs = 0
    for _ in range(1, max_it + 1):
        w = A @ v; matvecs += 1
        lam = float(v @ w)
        if np.linalg.norm(w - lam * v) < TOL:
            return lam, matvecs, True
        v = w / np.linalg.norm(w)
    return lam, matvecs, False

def run_subspace(A, X0, max_it=200):
    Q, _ = np.linalg.qr(X0)
    k = Q.shape[1]
    matvecs = 0
    for _ in range(1, max_it + 1):
        W = A @ Q; matvecs += k
        H = Q.T @ W
        evals, evecs = np.linalg.eigh(H)
        lam = float(evals[-1])
        v = Q @ evecs[:, -1]
        Av = W @ evecs[:, -1]
        if np.linalg.norm(Av - lam * v) < TOL:
            return lam, matvecs, True
        Q, _ = np.linalg.qr(W)
    return lam, matvecs, False

def run_lanczos(A, x0, max_it=80):
    n = A.shape[0]
    Q = np.zeros((n, max_it))
    alphas = np.zeros(max_it)
    betas = np.zeros(max_it)
    Q[:, 0] = x0 / np.linalg.norm(x0)
    matvecs = 0
    for j in range(max_it):
        w = A @ Q[:, j]; matvecs += 1
        if j > 0:
            w = w - betas[j - 1] * Q[:, j - 1]
        alpha = float(Q[:, j] @ w)
        alphas[j] = alpha
        w = w - alpha * Q[:, j]
        # True two-pass full reorthogonalization (CGS2)
        for _ in range(2):
            h = Q[:, :j+1].T @ w
            w = w - Q[:, :j+1] @ h
        beta = float(np.linalg.norm(w))
        T = np.diag(alphas[:j+1])
        if j > 0:
            off = betas[:j]
            T += np.diag(off, 1) + np.diag(off, -1)
        evals, evecs = np.linalg.eigh(T)
        lam = float(evals[-1])
        ritz_err = abs(beta * float(evecs[-1, -1]))
        if ritz_err < TOL:
            return lam, matvecs, True
        if j + 1 < max_it:
            if beta < 1e-14:
                return lam, matvecs, True
            betas[j] = beta
            Q[:, j + 1] = w / beta
    return lam, matvecs, False

def run_rqi_warm(A, x0, warm_steps=15, max_it=40):
    # Warm-start power steps + Rayleigh Quotient Iteration (each linear solve counted as 1 heavy O(n^3) op)
    n = A.shape[0]
    v = x0 / np.linalg.norm(x0)
    ops = 0
    I = np.eye(n)
    for _ in range(warm_steps):
        w = A @ v; ops += 1
        v = w / np.linalg.norm(w)
    for _ in range(max_it):
        w = A @ v; ops += 1
        lam = float(v @ w)
        if np.linalg.norm(w - lam * v) < TOL:
            return lam, ops, True
        try:
            y = np.linalg.solve(A - lam * I, v); ops += 1
        except np.linalg.LinAlgError:
            return lam, ops, True
        v = y / np.linalg.norm(y)
    return lam, ops, False

def main():
    seeds = list(range(401, 413))
    mv = {m: [] for m in ("Lanczos", "Power", "Subspace4", "RQI_Warm")}
    ms = {m: [] for m in ("Lanczos", "Power", "Subspace4", "RQI_Warm")}
    acc_ok = {m: 0 for m in mv}
    for s in seeds:
        A, true_lam = make_clustered_spd(s, n=80)
        rng = np.random.default_rng(s + 1000)
        x0 = rng.standard_normal(80)
        X0 = np.column_stack([x0, rng.standard_normal((80, 3))])
        for name, fn, arg in [
            ("Lanczos", run_lanczos, x0),
            ("Power", run_power, x0),
            ("Subspace4", run_subspace, X0),
            ("RQI_Warm", run_rqi_warm, x0),
        ]:
            t0 = time.perf_counter()
            lam, cnt, ok = fn(A, arg)
            dt = (time.perf_counter() - t0) * 1000.0
            mv[name].append(cnt)
            ms[name].append(dt)
            if ok and abs(lam - true_lam) < 1e-6:
                acc_ok[name] += 1

    summary = {m: {
        "matvecs_mean": round(statistics.mean(mv[m]), 2),
        "matvecs_sd": round(statistics.stdev(mv[m]), 2),
        "time_ms_mean": round(statistics.mean(ms[m]), 3),
        "time_ms_sd": round(statistics.stdev(ms[m]), 3),
        "exact_max_eig_hits": acc_ok[m],
    } for m in mv}

    paired = {}
    for base in ("Power", "Subspace4", "RQI_Warm"):
        md, sd, tv = paired_t(mv["Lanczos"], mv[base])
        md_t, sd_t, tv_t = paired_t(ms["Lanczos"], ms[base])
        paired[base] = {
            "matvec_diff": round(md, 2), "matvec_sd_d": round(sd, 2), "matvec_t": round(tv, 3), "fewer_mv_sig": (md < 0 and abs(tv) > T_CRIT),
            "time_diff_ms": round(md_t, 3), "time_sd_d": round(sd_t, 3), "time_t": round(tv_t, 3), "faster_sig": (md_t < 0 and abs(tv_t) > T_CRIT),
            "baseline_exact_hits": acc_ok[base],
        }

    # Strict reliability-aware verdict: baseline must hit lambda_max 12/12 to count as beating Lanczos
    beats_pow_sub = paired["Power"]["fewer_mv_sig"] and paired["Subspace4"]["fewer_mv_sig"] and acc_ok["Lanczos"] == 12
    beats_rqi_reliably = (acc_ok["RQI_Warm"] < 12) or (paired["RQI_Warm"]["fewer_mv_sig"] and paired["RQI_Warm"]["faster_sig"])
    beats_rqi_time = paired["RQI_Warm"]["faster_sig"]
    if beats_pow_sub and paired["RQI_Warm"]["fewer_mv_sig"] and beats_rqi_time:
        verdict = "成立"
    elif beats_pow_sub and (beats_rqi_reliably or beats_rqi_time):
        verdict = "有条件成立"
    elif beats_pow_sub:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    with open("results.json", "w", encoding="utf-8") as fh:
        json.dump({"seeds": seeds, "n": 80, "t_crit": T_CRIT, "verdict": verdict, "summary": summary, "paired_vs_Lanczos": paired}, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.6), dpi=140)
    names = ["Lanczos", "Power", "Subspace4", "RQI_Warm"]
    colors = ["#2563eb", "#64748b", "#10b981", "#f97316"]
    m_vals = [summary[m]["matvecs_mean"] for m in names]
    m_sds = [summary[m]["matvecs_sd"] for m in names]
    hits = [summary[m]["exact_max_eig_hits"] for m in names]
    m_ymax = max(v + s for v, s in zip(m_vals, m_sds)) * 1.28
    b1 = axes[0].bar(names, m_vals, yerr=m_sds, capsize=4, color=colors, alpha=0.9)
    axes[0].set_title("Matrix Ops (Matvecs / Solves, ±1 SD)", fontsize=9.8, fontweight="bold")
    axes[0].set_ylabel("Ops to ||Av-λv|| < 1e-8 (lower is better)")
    axes[0].set_ylim(0, m_ymax)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    for b, v, s, h in zip(b1, m_vals, m_sds, hits):
        axes[0].text(b.get_x()+b.get_width()/2, v + s + m_ymax*0.03, f"{v:.1f}\n({h}/12)", ha="center", va="bottom", fontsize=8.0)

    t_vals = [summary[m]["time_ms_mean"] for m in names]
    t_sds = [summary[m]["time_ms_sd"] for m in names]
    t_ymax = max(v + s for v, s in zip(t_vals, t_sds)) * 1.28
    b2 = axes[1].bar(names, t_vals, yerr=t_sds, capsize=4, color=colors, alpha=0.9)
    axes[1].set_title("Wall-Clock Runtime (ms, ±1 SD)", fontsize=9.8, fontweight="bold")
    axes[1].set_ylabel("Time (ms, lower is better)")
    axes[1].set_ylim(0, t_ymax)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    for b, v, s in zip(b2, t_vals, t_sds):
        axes[1].text(b.get_x()+b.get_width()/2, v + s + t_ymax*0.03, f"{v:.2f}ms", ha="center", va="bottom", fontsize=8.2)

    fig.suptitle(f"P15: Lanczos vs Power/Subspace/RQI (n=80 Clustered SPD, 12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=10.8, fontweight="bold")
    plt.tight_layout()
    plt.savefig("benchmark_plot.png", dpi=140)
    print(f"P15 DONE verdict={verdict} Lanczos={summary['Lanczos']} Power={summary['Power']} Sub4={summary['Subspace4']} RQI={summary['RQI_Warm']}")

if __name__ == "__main__":
    main()
