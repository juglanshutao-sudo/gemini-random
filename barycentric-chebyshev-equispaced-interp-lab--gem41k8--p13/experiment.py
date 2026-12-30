#!/usr/bin/env python3
"""
Batch 41 - P13 (Exploratory R&D):
High-Degree Polynomial Interpolation & Runge Phenomenon (N=25 nodes on [-1, 1]):
Barycentric Lagrange (Chebyshev Nodes) vs Barycentric Lagrange (Equispaced) vs Natural Cubic Spline vs Piecewise Linear
on Analytic Runge-Type Functions (Primary) and C0 Kinked Functions (Control).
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

SEEDS = list(range(4101, 4113))  # 12 seeds, df=11, t_crit=2.201
T_CRIT_DF11 = 2.201


def paired_ttest(a, b, tol=1e-12):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if abs(mean_d) < tol and sd_d < tol:
        return mean_d, sd_d, 0.0, False
    t_val = (0.0 if mean_d == 0.0 else math.copysign(999.0, mean_d)) if sd_d == 0.0 else mean_d / (sd_d / math.sqrt(n))
    return mean_d, sd_d, float(t_val), abs(t_val) > T_CRIT_DF11


def barycentric_weights(nodes):
    n = len(nodes)
    w = np.ones(n, dtype=float)
    for j in range(n):
        diff = nodes[j] - np.delete(nodes, j)
        # Log-scaled product to prevent overflow on equispaced nodes
        sign = float(np.prod(np.sign(diff)))
        log_abs = float(np.sum(np.log(np.abs(diff))))
        w[j] = sign * math.exp(-log_abs)
    w /= np.max(np.abs(w))
    return w


def barycentric_eval(nodes, values, w, x_eval):
    out = np.zeros_like(x_eval, dtype=float)
    for idx, x in enumerate(x_eval):
        diff = x - nodes
        exact = np.where(np.abs(diff) < 1e-14)[0]
        if len(exact) > 0:
            out[idx] = values[exact[0]]
        else:
            terms = w / diff
            out[idx] = float(np.dot(terms, values) / np.sum(terms))
    return out


def natural_cubic_spline_eval(nodes, values, x_eval):
    n = len(nodes) - 1
    h = np.diff(nodes)
    # Tridiagonal system for second derivatives M_1..M_{n-1}
    A = np.zeros((n + 1, n + 1), dtype=float)
    rhs = np.zeros(n + 1, dtype=float)
    A[0, 0] = 1.0
    A[n, n] = 1.0
    for i in range(1, n):
        A[i, i - 1] = h[i - 1]
        A[i, i] = 2.0 * (h[i - 1] + h[i])
        A[i, i + 1] = h[i]
        rhs[i] = 6.0 * ((values[i + 1] - values[i]) / h[i] - (values[i] - values[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, rhs)
    out = np.zeros_like(x_eval, dtype=float)
    idxs = np.clip(np.searchsorted(nodes, x_eval) - 1, 0, n - 1)
    for k, (x, i) in enumerate(zip(x_eval, idxs)):
        hi = h[i]
        dx1 = nodes[i + 1] - x
        dx2 = x - nodes[i]
        out[k] = (
            M[i] * (dx1 ** 3) / (6.0 * hi)
            + M[i + 1] * (dx2 ** 3) / (6.0 * hi)
            + (values[i] - M[i] * hi * hi / 6.0) * (dx1 / hi)
            + (values[i + 1] - M[i + 1] * hi * hi / 6.0) * (dx2 / hi)
        )
    return out


def make_function(seed, kinked=False):
    rng = np.random.default_rng(seed)
    if not kinked:
        alpha = rng.uniform(14.0, 28.0)
        shift = rng.uniform(-0.25, 0.25)
        freq = rng.uniform(1.5, 3.5)
        return lambda x: 1.0 / (1.0 + alpha * (x - shift) ** 2) + 0.25 * np.cos(freq * x)
    else:
        c = rng.uniform(-0.45, 0.45)
        s = rng.uniform(0.8, 1.8)
        return lambda x: np.abs(x - c) * s + 0.2 * np.sin(2.0 * x)


def evaluate_regime(kinked, n_nodes=25):
    x_eval = np.linspace(-1.0, 1.0, 501)
    cheb_nodes = np.cos(np.pi * np.arange(n_nodes) / (n_nodes - 1))[::-1]
    equi_nodes = np.linspace(-1.0, 1.0, n_nodes)
    w_cheb = barycentric_weights(cheb_nodes)
    w_equi = barycentric_weights(equi_nodes)

    methods = ["Cheb_Barycentric", "Equi_Barycentric", "Cubic_Spline", "Piecewise_Linear"]
    log_errs = {m: [] for m in methods}
    times_ms = {m: [] for m in methods}

    for seed in SEEDS:
        fn = make_function(seed, kinked=kinked)
        y_true = fn(x_eval)
        y_cheb = fn(cheb_nodes)
        y_equi = fn(equi_nodes)

        for name, runner in [
            ("Cheb_Barycentric", lambda: barycentric_eval(cheb_nodes, y_cheb, w_cheb, x_eval)),
            ("Equi_Barycentric", lambda: barycentric_eval(equi_nodes, y_equi, w_equi, x_eval)),
            ("Cubic_Spline", lambda: natural_cubic_spline_eval(equi_nodes, y_equi, x_eval)),
            ("Piecewise_Linear", lambda: np.interp(x_eval, equi_nodes, y_equi)),
        ]:
            t0 = time.perf_counter()
            y_hat = runner()
            dt = (time.perf_counter() - t0) * 1000.0
            max_err = max(float(np.max(np.abs(y_hat - y_true))), 1e-16)
            log_errs[name].append(math.log10(max_err))
            times_ms[name].append(dt)

    summary = {}
    for m in methods:
        summary[m] = {
            "log10_maxerr_mean": float(np.mean(log_errs[m])),
            "log10_maxerr_std": float(np.std(log_errs[m], ddof=1)),
            "runtime_ms_mean": float(np.mean(times_ms[m])),
            "per_seed_log10": [float(v) for v in log_errs[m]],
        }
    tests = {}
    for base in ["Equi_Barycentric", "Cubic_Spline", "Piecewise_Linear"]:
        md, sd, tv, sig = paired_ttest(log_errs["Cheb_Barycentric"], log_errs[base])
        tests[f"Cheb_Barycentric_vs_{base}"] = {
            "mean_diff": md,
            "sd_diff": sd,
            "t_stat": tv,
            "significant_better": bool(sig and md < 0),
        }
    return summary, tests


def self_test():
    n = 15
    cheb = np.cos(np.pi * np.arange(n) / (n - 1))[::-1]
    w = barycentric_weights(cheb)
    xe = np.linspace(-1, 1, 200)
    # Exact polynomial of degree 8 should be recovered to machine precision
    poly = lambda x: x**8 - 2*x**5 + 0.5*x**2 - 1.0
    err = float(np.max(np.abs(barycentric_eval(cheb, poly(cheb), w, xe) - poly(xe))))
    assert err < 1e-12, f"Barycentric exact polynomial failed: {err}"
    print(f"SELF-TEST PASS: Barycentric Chebyshev recovers deg-8 polynomial to {err:.2e}.")


def run_benchmark(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sum_runge, tests_runge = evaluate_regime(kinked=False, n_nodes=25)
    sum_kink, tests_kink = evaluate_regime(kinked=True, n_nodes=25)

    all_sig_runge = all(v["significant_better"] for v in tests_runge.values())
    all_sig_kink = all(v["significant_better"] for v in tests_kink.values())
    any_sig_runge = any(v["significant_better"] for v in tests_runge.values())

    if all_sig_runge and all_sig_kink:
        verdict_cn, verdict_en = "成立", "SUPPORTED"
    elif all_sig_runge and not all_sig_kink:
        verdict_cn, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif any_sig_runge:
        verdict_cn, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_cn, verdict_en = "已否证", "FALSIFIED"

    results = {
        "project": "barycentric-chebyshev-equispaced-interp-lab--gem41k8--p13",
        "seeds": SEEDS,
        "n_nodes": 25,
        "t_crit_df11": T_CRIT_DF11,
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "regime_analytic_runge": {"summary": sum_runge, "paired_tests": tests_runge},
        "regime_c0_kinked": {"summary": sum_kink, "paired_tests": tests_kink},
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    methods = ["Cheb_Barycentric", "Equi_Barycentric", "Cubic_Spline", "Piecewise_Linear"]
    labels = ["Chebyshev\nBarycentric", "Equispaced\nBarycentric", "Natural\nCubic Spline", "Piecewise\nLinear"]
    colors = ["#059669", "#dc2626", "#2563eb", "#d97706"]

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.9), dpi=140)
    for ax, (title, summ) in zip(
        axes,
        [("Analytic Runge-Type Functions (N=25)", sum_runge), ("C0 Kinked Functions |x-c| (N=25)", sum_kink)],
    ):
        means = [summ[m]["log10_maxerr_mean"] for m in methods]
        stds = [summ[m]["log10_maxerr_std"] for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, means, yerr=stds, capsize=5, color=colors, alpha=0.9, edgecolor="#1e293b", linewidth=0.8)
        lo = min(m - s for m, s in zip(means, stds))
        hi = max(m + s for m, s in zip(means, stds))
        span = max(hi - lo, 2.0)
        ax.set_ylim(lo - 0.25 * span, hi + 0.25 * span)
        ax.axhline(0.0, color="#475569", linewidth=0.9)
        for bar, m_val, s_val in zip(bars, means, stds):
            y_txt = (m_val + s_val + 0.04 * span) if m_val >= 0 else (m_val - s_val - 0.04 * span)
            va = "bottom" if m_val >= 0 else "top"
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                y_txt,
                f"{m_val:+.2f}",
                ha="center",
                va=va,
                fontsize=9,
                fontweight="bold",
                color="#0f172a",
            )
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel("log10(Max Uniform Error) (lower is better)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P13 Barycentric Chebyshev vs Equispaced & Spline Interpolation (12 Seeds) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)

    print(f"P13 Verdict: {verdict_cn} ({verdict_en})")
    for reg_name, summ, tst in [("Analytic Runge", sum_runge, tests_runge), ("C0 Kinked", sum_kink, tests_kink)]:
        print(f"  [{reg_name}]")
        for m in methods:
            print(f"    {m:18s}: log10Err={summ[m]['log10_maxerr_mean']:+.3f} +/- {summ[m]['log10_maxerr_std']:.3f}")
        for k, v in tst.items():
            print(f"    t-test {k}: diff={v['mean_diff']:+.3f}, t={v['t_stat']:+.2f}, sig={v['significant_better']}")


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
