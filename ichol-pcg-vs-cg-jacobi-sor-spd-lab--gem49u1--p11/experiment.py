#!/usr/bin/env python3
"""
Batch 49 - P11 (V3): IC(0)-PCG vs Jacobi-PCG, Unpreconditioned CG, and SOR on Sparse SPD Systems.
12-seed reproducible benchmark (seeds 4901..4912; held-out seed 4900 for SOR omega tuning).
V3 fixes: pre-built CSR passed to SOR (fair timing), SOR residual-check work accounted (1.5*it),
IC(0) diagonal shift count logged, and IC(0)-PCG vs SOR paired t-test included.
"""
import argparse
import json
import math
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def build_2d_spd(nx: int, regime: str, rng: np.random.Generator):
    N = nx * nx
    if regime == "R1_Isotropic_Hetero":
        kx = np.exp(rng.normal(0.0, 0.8, size=(nx, nx)))
        ky = kx.copy()
        diag_shift = 0.0
    elif regime == "R2_Anisotropic_100x":
        kx = 100.0 * np.exp(rng.normal(0.0, 0.2, size=(nx, nx)))
        ky = 1.0 * np.exp(rng.normal(0.0, 0.2, size=(nx, nx)))
        diag_shift = 0.0
    elif regime == "R3_DiagDominant":
        kx = np.exp(rng.normal(0.0, 0.4, size=(nx, nx)))
        ky = kx.copy()
        diag_shift = 12.0
    else:
        raise ValueError(regime)

    rows = [[] for _ in range(N)]
    for j in range(nx):
        for i in range(nx):
            idx = j * nx + i
            diag = diag_shift
            if i > 0:
                w = 0.5 * (kx[j, i] + kx[j, i - 1])
                rows[idx].append((idx - 1, -w))
                diag += w
            else:
                diag += kx[j, i]
            if i < nx - 1:
                w = 0.5 * (kx[j, i] + kx[j, i + 1])
                rows[idx].append((idx + 1, -w))
                diag += w
            else:
                diag += kx[j, i]
            if j > 0:
                w = 0.5 * (ky[j, i] + ky[j - 1, i])
                rows[idx].append((idx - nx, -w))
                diag += w
            else:
                diag += ky[j, i]
            if j < nx - 1:
                w = 0.5 * (ky[j, i] + ky[j + 1, i])
                rows[idx].append((idx + nx, -w))
                diag += w
            else:
                diag += ky[j, i]
            rows[idx].append((idx, diag))
            rows[idx].sort(key=lambda t: t[0])

    indptr = np.zeros(N + 1, dtype=np.int32)
    indices = []
    data = []
    diag_arr = np.zeros(N, dtype=np.float64)
    for r in range(N):
        indptr[r] = len(indices)
        for c, v in rows[r]:
            indices.append(c)
            data.append(v)
            if c == r:
                diag_arr[r] = v
    indptr[N] = len(indices)
    indices = np.array(indices, dtype=np.int32)
    data = np.array(data, dtype=np.float64)

    x_true = rng.standard_normal(N)
    b = csr_matvec(indptr, indices, data, x_true)
    return indptr, indices, data, diag_arr, rows, b, x_true


def csr_matvec(indptr, indices, data, x):
    N = len(x)
    y = np.zeros(N, dtype=np.float64)
    for r in range(N):
        s = 0.0
        for p in range(indptr[r], indptr[r + 1]):
            s += data[p] * x[indices[p]]
        y[r] = s
    return y


def compute_ic0(rows, N):
    L_rows = [{c: v for c, v in rows[r] if c <= r} for r in range(N)]
    L_diag = np.zeros(N, dtype=np.float64)
    shift = 0.0
    for _ in range(5):
        L_work = [dict(d) for d in L_rows]
        if shift > 0.0:
            for r in range(N):
                L_work[r][r] *= (1.0 + shift)
        ok = True
        for r in range(N):
            cols_lt = sorted(c for c in L_work[r] if c < r)
            for c in cols_lt:
                s = L_work[r][c]
                for k, v_rk in L_work[r].items():
                    if k < c and k in L_work[c]:
                        s -= v_rk * L_work[c][k]
                L_work[r][c] = s / L_diag[c]
            s = L_work[r][r]
            for c in cols_lt:
                v = L_work[r][c]
                s -= v * v
            if s <= 1e-14:
                ok = False
                break
            L_diag[r] = math.sqrt(s)
            L_work[r][r] = L_diag[r]
        if ok:
            L_low = [[] for _ in range(N)]
            LT_up = [[] for _ in range(N)]
            for r in range(N):
                for c, v in L_work[r].items():
                    if c < r:
                        L_low[r].append((c, v))
                        LT_up[c].append((r, v))
            return L_diag, L_low, LT_up, (shift > 0.0)
        shift = 1e-4 if shift == 0.0 else shift * 10.0
    raise RuntimeError("IC(0) failed even with diagonal shift")


def ic0_solve(L_diag, L_low, LT_up, r_vec):
    N = len(r_vec)
    y = np.empty(N, dtype=np.float64)
    for i in range(N):
        s = r_vec[i]
        for c, v in L_low[i]:
            s -= v * y[c]
        y[i] = s / L_diag[i]
    z = np.empty(N, dtype=np.float64)
    for i in range(N - 1, -1, -1):
        s = y[i]
        for r, v in LT_up[i]:
            s -= v * z[r]
        z[i] = s / L_diag[i]
    return z


def solve_cg(indptr, indices, data, b, tol=1e-8, max_iter=1000, precond=None):
    N = len(b)
    x = np.zeros(N, dtype=np.float64)
    r = b.copy()
    bnorm = np.linalg.norm(b)
    if bnorm == 0.0:
        return x, 0, 0.0
    z = precond(r) if precond is not None else r.copy()
    p = z.copy()
    rz_old = float(np.dot(r, z))
    for it in range(1, max_iter + 1):
        Ap = csr_matvec(indptr, indices, data, p)
        pAp = float(np.dot(p, Ap))
        if pAp <= 1e-30:
            break
        alpha = rz_old / pAp
        x += alpha * p
        r -= alpha * Ap
        rel = float(np.linalg.norm(r) / bnorm)
        if rel <= tol:
            return x, it, rel
        z = precond(r) if precond is not None else r.copy()
        rz_new = float(np.dot(r, z))
        beta = rz_new / rz_old
        p = z + beta * p
        rz_old = rz_new
    rel = float(np.linalg.norm(r) / bnorm)
    return x, max_iter, rel


def solve_sor(indptr, indices, data, rows, diag_arr, b, omega=1.65, tol=1e-8, max_iter=1000):
    """SOR using pre-built CSR (no redundant CSR build inside timer)."""
    N = len(b)
    x = np.zeros(N, dtype=np.float64)
    bnorm = np.linalg.norm(b)
    if bnorm == 0.0:
        return x, 0, 0.0
    for it in range(1, max_iter + 1):
        for i in range(N):
            sigma = 0.0
            for c, v in rows[i]:
                if c != i:
                    sigma += v * x[c]
            x[i] = (1.0 - omega) * x[i] + (omega / diag_arr[i]) * (b[i] - sigma)
        if it % 2 == 0 or it == max_iter:
            r = b - csr_matvec(indptr, indices, data, x)
            rel = float(np.linalg.norm(r) / bnorm)
            if rel <= tol:
                return x, it, rel
    r = b - csr_matvec(indptr, indices, data, x)
    return x, max_iter, float(np.linalg.norm(r) / bnorm)


def paired_t_test(a, b):
    d = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(d)
    mean_d = float(np.mean(d))
    std_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (std_d / math.sqrt(n)) if std_d > 0 else (float("inf") if mean_d != 0 else 0.0)
    return mean_d, std_d, t_stat


def tune_sor_omega(nx=20):
    best = {}
    for idx, regime in enumerate(["R1_Isotropic_Hetero", "R2_Anisotropic_100x", "R3_DiagDominant"]):
        rng = np.random.default_rng(4900 * 10 + idx)
        indptr, indices, data, diag_arr, rows, b, _ = build_2d_spd(nx, regime, rng)
        best_om, best_it = 1.5, 10000
        for om in [1.0, 1.15, 1.3, 1.5, 1.65, 1.75, 1.85]:
            _, it, _ = solve_sor(indptr, indices, data, rows, diag_arr, b, omega=om, tol=1e-8, max_iter=1000)
            if it < best_it:
                best_it = it
                best_om = om
        best[regime] = best_om
    return best


def run_benchmark(out_dir: pathlib.Path):
    nx = 20
    seeds = list(range(4901, 4913))
    regimes = ["R1_Isotropic_Hetero", "R2_Anisotropic_100x", "R3_DiagDominant"]
    methods = ["IC(0)-PCG", "Jacobi-PCG", "Unprecond-CG", "SOR"]
    sor_omegas = tune_sor_omega(nx)

    raw = {r: {m: {"iters": [], "work_units": [], "rel_res": [], "time_ms": [], "converged": 0} for m in methods} for r in regimes}
    ic0_shifts = {r: 0 for r in regimes}

    for r_idx, regime in enumerate(regimes):
        for seed in seeds:
            rng = np.random.default_rng(seed * 100 + r_idx)
            indptr, indices, data, diag_arr, rows, b, _ = build_2d_spd(nx, regime, rng)
            inv_diag = 1.0 / diag_arr

            t0 = time.perf_counter()
            L_diag, L_low, LT_up, shifted = compute_ic0(rows, nx * nx)
            if shifted:
                ic0_shifts[regime] += 1
            _, it, rel = solve_cg(indptr, indices, data, b, precond=lambda v: ic0_solve(L_diag, L_low, LT_up, v))
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["IC(0)-PCG"]["iters"].append(it)
            raw[regime]["IC(0)-PCG"]["work_units"].append(2.0 + 2.0 * it)
            raw[regime]["IC(0)-PCG"]["rel_res"].append(rel)
            raw[regime]["IC(0)-PCG"]["time_ms"].append(t_ms)
            if rel <= 1e-8:
                raw[regime]["IC(0)-PCG"]["converged"] += 1

            t0 = time.perf_counter()
            _, it, rel = solve_cg(indptr, indices, data, b, precond=lambda v: inv_diag * v)
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["Jacobi-PCG"]["iters"].append(it)
            raw[regime]["Jacobi-PCG"]["work_units"].append(1.1 * it)
            raw[regime]["Jacobi-PCG"]["rel_res"].append(rel)
            raw[regime]["Jacobi-PCG"]["time_ms"].append(t_ms)
            if rel <= 1e-8:
                raw[regime]["Jacobi-PCG"]["converged"] += 1

            t0 = time.perf_counter()
            _, it, rel = solve_cg(indptr, indices, data, b, precond=None)
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["Unprecond-CG"]["iters"].append(it)
            raw[regime]["Unprecond-CG"]["work_units"].append(1.0 * it)
            raw[regime]["Unprecond-CG"]["rel_res"].append(rel)
            raw[regime]["Unprecond-CG"]["time_ms"].append(t_ms)
            if rel <= 1e-8:
                raw[regime]["Unprecond-CG"]["converged"] += 1

            # SOR work_units = 1.0*it (sweeps) + 0.5*it (residual check every 2 steps) = 1.5*it
            t0 = time.perf_counter()
            _, it, rel = solve_sor(indptr, indices, data, rows, diag_arr, b, omega=sor_omegas[regime])
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["SOR"]["iters"].append(it)
            raw[regime]["SOR"]["work_units"].append(1.5 * it)
            raw[regime]["SOR"]["rel_res"].append(rel)
            raw[regime]["SOR"]["time_ms"].append(t_ms)
            if rel <= 1e-8:
                raw[regime]["SOR"]["converged"] += 1

    summary = {}
    stats = {}
    for regime in regimes:
        summary[regime] = {}
        for m in methods:
            d = raw[regime][m]
            summary[regime][m] = {
                "mean_iters": round(float(np.mean(d["iters"])), 2),
                "std_iters": round(float(np.std(d["iters"], ddof=1)), 2),
                "mean_work": round(float(np.mean(d["work_units"])), 2),
                "mean_time_ms": round(float(np.mean(d["time_ms"])), 2),
                "converged_count": d["converged"],
                "floor_censored_count": 12 - d["converged"],
            }
        md_it, _, t_it = paired_t_test(raw[regime]["IC(0)-PCG"]["iters"], raw[regime]["Jacobi-PCG"]["iters"])
        md_wk, _, t_wk = paired_t_test(raw[regime]["IC(0)-PCG"]["work_units"], raw[regime]["Jacobi-PCG"]["work_units"])
        md_sor, _, t_sor = paired_t_test(raw[regime]["IC(0)-PCG"]["work_units"], raw[regime]["SOR"]["work_units"])
        iter_red_pct = 100.0 * (1.0 - summary[regime]["IC(0)-PCG"]["mean_iters"] / summary[regime]["Jacobi-PCG"]["mean_iters"])
        work_red_pct = 100.0 * (1.0 - summary[regime]["IC(0)-PCG"]["mean_work"] / summary[regime]["Jacobi-PCG"]["mean_work"])
        work_red_sor_pct = 100.0 * (1.0 - summary[regime]["IC(0)-PCG"]["mean_work"] / summary[regime]["SOR"]["mean_work"])
        stats[regime] = {
            "iter_reduction_vs_jacobi_pct": round(iter_red_pct, 2),
            "work_reduction_vs_jacobi_pct": round(work_red_pct, 2),
            "t_stat_iters_vs_jacobi": round(t_it, 3),
            "t_stat_work_vs_jacobi": round(t_wk, 3),
            "work_reduction_vs_sor_pct": round(work_red_sor_pct, 2),
            "t_stat_work_vs_sor": round(t_sor, 3),
            "significant_iters_p05": abs(t_it) > 2.201 and md_it < 0,
            "significant_work_p05": abs(t_wk) > 2.201 and md_wk < 0,
            "significant_work_vs_sor_p05": abs(t_sor) > 2.201 and md_sor < 0,
        }

    r1_ok = stats["R1_Isotropic_Hetero"]["iter_reduction_vs_jacobi_pct"] >= 40.0 and stats["R1_Isotropic_Hetero"]["significant_work_p05"] and stats["R1_Isotropic_Hetero"]["significant_work_vs_sor_p05"]
    r2_ok = stats["R2_Anisotropic_100x"]["iter_reduction_vs_jacobi_pct"] >= 40.0 and stats["R2_Anisotropic_100x"]["significant_work_p05"] and stats["R2_Anisotropic_100x"]["significant_work_vs_sor_p05"]
    r3_strong = stats["R3_DiagDominant"]["work_reduction_vs_jacobi_pct"] >= 15.0 and stats["R3_DiagDominant"]["significant_work_p05"]

    if r1_ok and r2_ok and r3_strong:
        verdict = "成立"
        verdict_en = "SUPPORTED"
    elif r1_ok and r2_ok and not r3_strong:
        verdict = "有条件成立"
        verdict_en = "CONDITIONALLY SUPPORTED"
    elif r1_ok or r2_ok:
        verdict = "部分成立"
        verdict_en = "PARTIALLY SUPPORTED"
    else:
        verdict = "已否证"
        verdict_en = "REFUTED"

    results = {
        "batch": "20261231-gem-49u1",
        "project": "P11",
        "grid_size": f"{nx}x{nx} (N={nx*nx})",
        "tol": 1e-8,
        "seeds": seeds,
        "sor_tuned_omegas_seed4900": sor_omegas,
        "ic0_shift_triggered_count": ic0_shifts,
        "summary": summary,
        "paired_t_tests_df11_tcrit2_201": stats,
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), dpi=160)
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    titles = [
        "R1: Isotropic Hetero (N=400)",
        "R2: Anisotropic 100x (N=400)",
        "R3: Diag-Dominant (A+12I)",
    ]
    for ax, regime, title in zip(axes, regimes, titles):
        x = np.arange(len(methods))
        means = [summary[regime][m]["mean_work"] for m in methods]
        iters = [summary[regime][m]["mean_iters"] for m in methods]
        bars = ax.bar(x, means, color=colors, width=0.62, edgecolor="#1e293b", linewidth=0.8)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(["IC(0)-PCG", "Jacobi", "CG", "SOR"], fontsize=9.5)
        ax.set_ylabel("Equivalent Matvec Work Units", fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.margins(y=0.18)
        for bar, wk, it in zip(bars, means, iters):
            h = bar.get_height()
            if h >= max(means) * 0.22:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h * 0.5,
                    f"{wk:.1f}w\n({it:.0f}it)",
                    ha="center", va="center",
                    color="white", fontsize=8.5, fontweight="bold"
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h + max(means) * 0.03,
                    f"{wk:.1f}w ({it:.0f}it)",
                    ha="center", va="bottom",
                    color="#0f172a", fontsize=8.2, fontweight="bold"
                )
    fig.suptitle(f"IC(0)-PCG vs Jacobi-PCG, CG & SOR on Sparse 2D SPD (12 Seeds) — Verdict: {verdict_en}", fontsize=12.2, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    out = pathlib.Path(__file__).resolve().parent
    res = run_benchmark(out)
    print(json.dumps({
        "verdict": res["verdict"],
        "verdict_en": res["verdict_en"],
        "ic0_shifts": res["ic0_shift_triggered_count"],
        "summary": res["summary"],
        "stats": res["paired_t_tests_df11_tcrit2_201"],
    }, indent=2, ensure_ascii=False))
