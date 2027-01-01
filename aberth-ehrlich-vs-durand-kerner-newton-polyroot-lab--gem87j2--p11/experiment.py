#!/usr/bin/env python3
"""
Batch 87 P11 Exploratory R&D:
Aberth-Ehrlich vs Durand-Kerner vs Newton-Horner Deflation vs Companion Matrix
for simultaneous polynomial root-finding across 3 conditioning regimes (12 seeds).
"""
import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(12))
T_CRIT_DF11 = 2.201


def paired_t_df11(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = a - b
    n = len(d)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9),
            "df": n - 1,
            "significant_p05": bool(abs(mean_d) > 1e-18),
            "deterministic": True,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": float(t_stat),
        "df": n - 1,
        "significant_p05": bool(abs(t_stat) > T_CRIT_DF11),
        "deterministic": False,
    }


def poly_eval_deriv(coeffs, z):
    """Horner evaluation of p(z) and p'(z). coeffs[0] is leading coeff (monic=1)."""
    p = coeffs[0]
    dp = 0.0 + 0.0j
    for c in coeffs[1:]:
        dp = dp * z + p
        p = p * z + c
    return p, dp


def poly_eval(coeffs, z):
    p = coeffs[0]
    for c in coeffs[1:]:
        p = p * z + c
    return p


def cauchy_radius(coeffs):
    """Cauchy upper bound on root moduli for monic polynomial."""
    return 1.0 + max(abs(c) for c in coeffs[1:])


def init_circle_roots(coeffs, n):
    """Asymmetric circle initialization (Aberth 1973)."""
    r = cauchy_radius(coeffs) * 0.65
    center = -coeffs[1] / n
    angles = np.array([2.0 * math.pi * k / n + 0.1234567 for k in range(n)])
    return center + r * np.exp(1j * angles)


def hausdorff_root_error(est, truth):
    """Symmetric Hausdorff distance between estimated and true root sets."""
    est = np.asarray(est, dtype=np.complex128)
    truth = np.asarray(truth, dtype=np.complex128)
    d1 = max(float(np.min(np.abs(e - truth))) for e in est)
    d2 = max(float(np.min(np.abs(t - est))) for t in truth)
    return max(d1, d2)


def max_residual(coeffs, roots):
    return max(abs(poly_eval(coeffs, z)) for z in roots)


def solve_aberth_ehrlich(coeffs, max_iter=200, tol=1e-12):
    n = len(coeffs) - 1
    z = init_circle_roots(coeffs, n).astype(np.complex128)
    trace = []
    iters = max_iter
    for it in range(1, max_iter + 1):
        max_step = 0.0
        for i in range(n):
            p, dp = poly_eval_deriv(coeffs, z[i])
            if abs(p) <= tol:
                continue
            if abs(dp) <= 1e-30:
                dp = 1e-30 + 0j
            w_inv = dp / p
            s = 0.0 + 0.0j
            for j in range(n):
                if j != i:
                    diff = z[i] - z[j]
                    if abs(diff) > 1e-30:
                        s += 1.0 / diff
            denom = w_inv - s
            if abs(denom) <= 1e-30:
                step = 0.0j
            else:
                step = 1.0 / denom
            z[i] -= step
            if abs(step) > max_step:
                max_step = abs(step)
        res = max_residual(coeffs, z)
        trace.append(res)
        if max_step < tol and res < 1e-10:
            iters = it
            break
    return z, iters, trace


def solve_durand_kerner(coeffs, max_iter=200, tol=1e-12):
    n = len(coeffs) - 1
    z = init_circle_roots(coeffs, n).astype(np.complex128)
    trace = []
    iters = max_iter
    for it in range(1, max_iter + 1):
        max_step = 0.0
        for i in range(n):
            p = poly_eval(coeffs, z[i])
            denom = 1.0 + 0.0j
            for j in range(n):
                if j != i:
                    denom *= (z[i] - z[j])
            if abs(denom) <= 1e-30:
                step = 0.0j
            else:
                step = p / denom
            z[i] -= step
            if abs(step) > max_step:
                max_step = abs(step)
        res = max_residual(coeffs, z)
        trace.append(res)
        if max_step < tol and res < 1e-10:
            iters = it
            break
    return z, iters, trace


def deflate_poly(coeffs, root):
    """Synthetic division by (z - root)."""
    out = [coeffs[0]]
    for c in coeffs[1:-1]:
        out.append(out[-1] * root + c)
    return np.array(out, dtype=np.complex128)


def solve_newton_deflation(coeffs, max_iter_per_root=80, tol=1e-12):
    """Sequential Newton-Horner with forward synthetic deflation (no final polishing)."""
    n = len(coeffs) - 1
    curr = np.array(coeffs, dtype=np.complex128)
    roots = []
    total_iters = 0
    for k in range(n):
        deg = len(curr) - 1
        if deg == 1:
            roots.append(-curr[1] / curr[0])
            total_iters += 1
            break
        z = (0.37 + 0.81j) * (1.0 + 0.1 * k)
        for it in range(1, max_iter_per_root + 1):
            p, dp = poly_eval_deriv(curr, z)
            total_iters += 1
            if abs(p) <= tol:
                break
            if abs(dp) <= 1e-30:
                z += 0.1 + 0.1j
                continue
            step = p / dp
            z -= step
            if abs(step) < tol:
                break
        roots.append(z)
        curr = deflate_poly(curr, z)
    return np.array(roots, dtype=np.complex128), total_iters / n


def solve_companion_qr(coeffs):
    return np.roots(coeffs)


def generate_instance(regime, seed):
    rng = np.random.default_rng(1000 + seed * 37)
    if regime == "well_separated_deg12":
        n = 12
        angles = np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.uniform(-0.15, 0.15, n)
        radii = rng.uniform(0.6, 1.8, n)
        roots = radii * np.exp(1j * angles)
    elif regime == "clustered_near_multiple_deg10":
        # 3 tightly clustered roots (eps=1e-2) + 7 well-separated roots
        center = rng.uniform(-0.5, 0.5) + 1j * rng.uniform(-0.5, 0.5)
        eps = 1e-2
        c_angles = np.array([0.0, 2 * math.pi / 3, 4 * math.pi / 3]) + rng.uniform(0, 0.5)
        cluster = center + eps * np.exp(1j * c_angles)
        other_angles = np.linspace(0, 2 * math.pi, 7, endpoint=False) + rng.uniform(-0.1, 0.1, 7)
        other_radii = rng.uniform(1.1, 1.9, 7)
        roots = np.concatenate([cluster, other_radii * np.exp(1j * other_angles)])
    elif regime == "wilkinson_like_deg14":
        # Scaled Wilkinson-like real roots on [0.1, 1.4] with tiny seed perturbation
        base = np.linspace(0.1, 1.4, 14)
        roots = base + rng.normal(0.0, 1e-4, 14) + 0j
    else:
        raise ValueError(regime)
    coeffs = np.poly(roots).astype(np.complex128)
    return coeffs, roots


def run_experiments():
    regimes = [
        "well_separated_deg12",
        "clustered_near_multiple_deg10",
        "wilkinson_like_deg14",
    ]
    methods = ["aberth_ehrlich", "durand_kerner", "newton_deflation", "companion_qr"]
    raw = {r: {m: {"iters": [], "hausdorff": [], "residual": [], "time_ms": []} for m in methods} for r in regimes}
    traces_seed0 = {}

    for regime in regimes:
        for seed in SEEDS:
            coeffs, truth = generate_instance(regime, seed)

            t0 = time.perf_counter()
            z_ae, it_ae, tr_ae = solve_aberth_ehrlich(coeffs)
            t_ae = (time.perf_counter() - t0) * 1000.0

            t0 = time.perf_counter()
            z_dk, it_dk, tr_dk = solve_durand_kerner(coeffs)
            t_dk = (time.perf_counter() - t0) * 1000.0

            t0 = time.perf_counter()
            z_nd, it_nd = solve_newton_deflation(coeffs)
            t_nd = (time.perf_counter() - t0) * 1000.0

            t0 = time.perf_counter()
            z_qr = solve_companion_qr(coeffs)
            t_qr = (time.perf_counter() - t0) * 1000.0

            for m, z, it, tm in [
                ("aberth_ehrlich", z_ae, it_ae, t_ae),
                ("durand_kerner", z_dk, it_dk, t_dk),
                ("newton_deflation", z_nd, it_nd, t_nd),
                ("companion_qr", z_qr, 0.0, t_qr),
            ]:
                raw[regime][m]["iters"].append(float(it))
                raw[regime][m]["hausdorff"].append(float(hausdorff_root_error(z, truth)))
                raw[regime][m]["residual"].append(float(max_residual(coeffs, z)))
                raw[regime][m]["time_ms"].append(float(tm))

            if seed == 0 and regime in ("well_separated_deg12", "clustered_near_multiple_deg10"):
                traces_seed0[regime] = {"aberth_ehrlich": tr_ae, "durand_kerner": tr_dk}

    summary = {}
    for regime in regimes:
        summary[regime] = {}
        for m in methods:
            summary[regime][m] = {
                k: {
                    "mean": float(np.mean(v)),
                    "sd": float(np.std(v, ddof=1)),
                    "max": float(np.max(v)),
                    "min": float(np.min(v)),
                }
                for k, v in raw[regime][m].items()
            }

    tests = {
        "H1_well_sep_ae_vs_dk_iters": paired_t_df11(
            raw["well_separated_deg12"]["durand_kerner"]["iters"],
            raw["well_separated_deg12"]["aberth_ehrlich"]["iters"],
        ),
        "H2_wilkinson_ae_vs_nd_hausdorff": paired_t_df11(
            raw["wilkinson_like_deg14"]["newton_deflation"]["hausdorff"],
            raw["wilkinson_like_deg14"]["aberth_ehrlich"]["hausdorff"],
        ),
        "H3a_clustered_ae_vs_dk_iters": paired_t_df11(
            raw["clustered_near_multiple_deg10"]["durand_kerner"]["iters"],
            raw["clustered_near_multiple_deg10"]["aberth_ehrlich"]["iters"],
        ),
        "H3b_well_sep_qr_vs_ae_time": paired_t_df11(
            raw["well_separated_deg12"]["aberth_ehrlich"]["time_ms"],
            raw["well_separated_deg12"]["companion_qr"]["time_ms"],
        ),
    }

    h1_pass = tests["H1_well_sep_ae_vs_dk_iters"]["significant_p05"] and tests["H1_well_sep_ae_vs_dk_iters"]["mean_diff"] > 0
    h2_pass = tests["H2_wilkinson_ae_vs_nd_hausdorff"]["significant_p05"] and tests["H2_wilkinson_ae_vs_nd_hausdorff"]["mean_diff"] > 0
    h3a_pass = tests["H3a_clustered_ae_vs_dk_iters"]["significant_p05"] and tests["H3a_clustered_ae_vs_dk_iters"]["mean_diff"] > 0
    h3b_qr_faster = tests["H3b_well_sep_qr_vs_ae_time"]["significant_p05"] and tests["H3b_well_sep_qr_vs_ae_time"]["mean_diff"] > 0

    verdict = "有条件成立" if (h1_pass and h2_pass and h3a_pass and h3b_qr_faster) else ("成立" if (h1_pass and h2_pass) else "部分成立")

    out = {
        "project": "aberth-ehrlich-vs-durand-kerner-newton-polyroot-lab--gem87j2--p11",
        "seeds": SEEDS,
        "verdict": verdict,
        "hypotheses": {
            "H1": "On well-separated deg-12 polynomials, Aberth-Ehrlich needs significantly fewer iterations than Durand-Kerner (df=11, p<0.05).",
            "H2": "On ill-conditioned Wilkinson-like deg-14 polynomials, Aberth-Ehrlich achieves significantly lower root Hausdorff error than Newton-Horner deflation.",
            "H3": "Under clustered near-multiple roots, Aberth-Ehrlich still converges in fewer iterations than Durand-Kerner, though LAPACK companion QR (np.roots) remains faster in wall-clock time than pure-Python Aberth-Ehrlich.",
        },
        "hypothesis_outcomes": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "H3a_clustered_iters_pass": h3a_pass,
            "H3b_companion_qr_faster": h3b_qr_faster,
        },
        "tests": tests,
        "summary": summary,
    }
    Path("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(summary, traces_seed0)
    print(json.dumps({
        "verdict": verdict,
        "H1_mean_iter_diff": round(tests["H1_well_sep_ae_vs_dk_iters"]["mean_diff"], 2),
        "H1_t": round(tests["H1_well_sep_ae_vs_dk_iters"]["t_stat"], 2),
        "H2_wilk_ae_err": summary["wilkinson_like_deg14"]["aberth_ehrlich"]["hausdorff"]["mean"],
        "H2_wilk_nd_err": summary["wilkinson_like_deg14"]["newton_deflation"]["hausdorff"]["mean"],
        "H2_t": round(tests["H2_wilkinson_ae_vs_nd_hausdorff"]["t_stat"], 2),
        "H3a_clust_ae_it": round(summary["clustered_near_multiple_deg10"]["aberth_ehrlich"]["iters"]["mean"], 2),
        "H3a_clust_dk_it": round(summary["clustered_near_multiple_deg10"]["durand_kerner"]["iters"]["mean"], 2),
        "H3b_ae_ms": round(summary["well_separated_deg12"]["aberth_ehrlich"]["time_ms"]["mean"], 3),
        "H3b_qr_ms": round(summary["well_separated_deg12"]["companion_qr"]["time_ms"]["mean"], 3),
    }, ensure_ascii=False))


def make_plot(summary, traces_seed0):
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=150)
    fig.patch.set_facecolor("white")

    regimes = ["well_separated_deg12", "clustered_near_multiple_deg10", "wilkinson_like_deg14"]
    r_labels = ["Well-Sep\n(deg 12)", "Clustered\n(deg 10)", "Wilkinson-like\n(deg 14)"]
    x = np.arange(len(regimes))
    w = 0.25

    # Panel 1: Iterations
    ax = axes[0]
    m_it = [("aberth_ehrlich", "Aberth-Ehrlich", "#2563eb"),
            ("durand_kerner", "Durand-Kerner", "#f59e0b"),
            ("newton_deflation", "Newton-Defl (avg/root)", "#dc2626")]
    for idx, (m, lbl, col) in enumerate(m_it):
        means = [summary[r][m]["iters"]["mean"] for r in regimes]
        sds = [summary[r][m]["iters"]["sd"] for r in regimes]
        bars = ax.bar(x + (idx - 1) * w, means, w, yerr=sds, capsize=3, label=lbl, color=col, alpha=0.88)
        for b, val, sd in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width() / 2, val + sd + 3.5, (f"{val:.0f}+" if val >= 199.9 else f"{val:.1f}"),
                    ha="center", va="bottom", fontsize=7.5, color="#1f2937")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Iterations to Convergence", fontsize=9.5)
    ax.set_title("A. Convergence Iterations (12 Seeds, Mean ± SD)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(summary[r]["durand_kerner"]["iters"]["mean"] for r in regimes) * 1.25)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend(fontsize=8, loc="upper left", frameon=True)

    # Panel 2: Root-Matching Hausdorff Error (log10)
    ax = axes[1]
    m_all = [("aberth_ehrlich", "Aberth-Ehrlich", "#2563eb"),
             ("durand_kerner", "Durand-Kerner", "#f59e0b"),
             ("newton_deflation", "Newton-Deflation", "#dc2626"),
             ("companion_qr", "Companion QR", "#10b981")]
    w4 = 0.19
    for idx, (m, lbl, col) in enumerate(m_all):
        means = [max(summary[r][m]["hausdorff"]["mean"], 1e-16) for r in regimes]
        ax.bar(x + (idx - 1.5) * w4, means, w4, label=lbl, color=col, alpha=0.88)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Root Hausdorff Error (log scale)", fontsize=9.5)
    ax.set_title("B. Root Accuracy Across Conditioning Regimes", fontsize=10.5, fontweight="bold")
    ax.set_ylim(1e-16, 1e1)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend(fontsize=7.8, loc="upper left", frameon=True)

    # Panel 3: Residual Convergence Trace (Seed 0)
    ax = axes[2]
    for r_key, ls, tag in [("well_separated_deg12", "-", "Well-Sep"), ("clustered_near_multiple_deg10", "--", "Clustered")]:
        tr_ae = [max(v, 1e-16) for v in traces_seed0[r_key]["aberth_ehrlich"]]
        tr_dk = [max(v, 1e-16) for v in traces_seed0[r_key]["durand_kerner"]]
        ax.semilogy(range(1, len(tr_ae) + 1), tr_ae, linestyle=ls, color="#2563eb", lw=2.0, label=f"AE ({tag})")
        ax.semilogy(range(1, len(tr_dk) + 1), tr_dk, linestyle=ls, color="#f59e0b", lw=1.8, label=f"DK ({tag})")
    ax.axhline(1e-10, color="#6b7280", linestyle=":", lw=1.1, label="Tol 1e-10")
    ax.set_xlabel("Iteration", fontsize=9.5)
    ax.set_ylabel("Max |p(z_i)| Residual (log scale)", fontsize=9.5)
    ax.set_title("C. Seed-0 Residual Trace: Cubic vs Quadratic", fontsize=10.5, fontweight="bold")
    ax.set_ylim(1e-16, 1e4)
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.legend(fontsize=7.8, loc="upper right", frameon=True)

    fig.suptitle("Batch 87 P11: Aberth-Ehrlich vs Durand-Kerner, Newton-Deflation & Companion QR", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_experiments()
