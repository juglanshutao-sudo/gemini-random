import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qr_lstsq import solve_normal_eq, solve_via_qr, qr_cgs, qr_mgs, qr_householder


def make_problem(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    m, n = 40, 10
    if regime == "well_conditioned":
        A = rng.normal(0.0, 1.0, size=(m, n))
    elif regime == "vandermonde":
        t = np.linspace(0.0, 1.0, m)
        A = np.vander(t, N=n, increasing=True)
    elif regime == "lauchli_1e7":
        eps = 1e-7
        A = np.vstack([np.ones((1, n)), eps * np.eye(n)])
        m = n + 1
    elif regime == "hilbert_tall":
        i = np.arange(1, m + 1)[:, None]
        j = np.arange(1, n + 1)[None, :]
        A = 1.0 / (i + j - 1.0)
    else:
        raise ValueError(regime)
    x_true = rng.normal(0.0, 1.0, size=n)
    # Small orthogonal residual so it's a true least-squares problem
    Q_full, _ = np.linalg.qr(A, mode="complete")
    orth_noise = Q_full[:, n:] @ rng.normal(0.0, 1e-4, size=m - n) if m > n else 0.0
    b = A @ x_true + orth_noise
    return A, b, x_true


def make_kappa_matrix(kappa: float, seed: int, m: int = 40, n: int = 10):
    rng = np.random.default_rng(seed)
    U, _ = np.linalg.qr(rng.normal(size=(m, n)))
    V, _ = np.linalg.qr(rng.normal(size=(n, n)))
    s = np.geomspace(1.0, 1.0 / kappa, n)
    A = U @ np.diag(s) @ V.T
    x_true = rng.normal(size=n)
    b = A @ x_true
    return A, b, x_true


def run_benchmark():
    n_seeds = 8
    regimes = ["well_conditioned", "vandermonde", "lauchli_1e7", "hilbert_tall"]
    methods = [
        ("Normal Eq (Chol)", lambda A, b: solve_normal_eq(A, b)),
        ("Classical GS", lambda A, b: solve_via_qr(qr_cgs, A, b)),
        ("Modified GS", lambda A, b: solve_via_qr(qr_mgs, A, b)),
        ("Householder QR", lambda A, b: solve_via_qr(qr_householder, A, b)),
    ]
    summary = {"n_seeds": n_seeds, "regimes": {}, "kappa_sweep": {}}

    for regime in regimes:
        per_m = {m: {"sol_err": [], "orth_err": [], "time_ms": [], "chol_ok": []} for m, _ in methods}
        for s in range(n_seeds):
            A, b, x_true = make_problem(regime, 300 + s)
            x_norm = float(np.linalg.norm(x_true))
            for label, fn in methods:
                t0 = time.perf_counter()
                x, orth, ok = fn(A, b)
                t1 = time.perf_counter()
                per_m[label]["sol_err"].append(float(np.linalg.norm(x - x_true) / x_norm))
                per_m[label]["orth_err"].append(orth if np.isfinite(orth) else np.nan)
                per_m[label]["time_ms"].append((t1 - t0) * 1000.0)
                per_m[label]["chol_ok"].append(1.0 if ok else 0.0)
        summary["regimes"][regime] = {}
        for label, d in per_m.items():
            orth_valid = [v for v in d["orth_err"] if np.isfinite(v)]
            summary["regimes"][regime][label] = {
                "sol_err_mean": float(np.mean(d["sol_err"])),
                "sol_err_std": float(np.std(d["sol_err"])),
                "orth_err_mean": float(np.mean(orth_valid)) if orth_valid else None,
                "time_ms_mean": float(np.mean(d["time_ms"])),
                "chol_ok_rate": float(np.mean(d["chol_ok"])),
            }

    kappas = [1e1, 1e3, 1e5, 1e7, 1e9, 1e11]
    summary["kappa_sweep"]["kappas"] = kappas
    for label, fn in methods:
        sol_curve, orth_curve = [], []
        for kap in kappas:
            errs, oerrs = [], []
            for s in range(6):
                A, b, x_true = make_kappa_matrix(kap, 400 + s)
                x, orth, _ = fn(A, b)
                errs.append(float(np.linalg.norm(x - x_true) / np.linalg.norm(x_true)))
                if np.isfinite(orth):
                    oerrs.append(orth)
            sol_curve.append(float(np.mean(errs)))
            orth_curve.append(float(np.mean(oerrs)) if oerrs else None)
        summary["kappa_sweep"][label] = {"sol_err": sol_curve, "orth_err": orth_curve}

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark_summary.json").write_text(json.dumps(summary, indent=2))

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    fig.suptitle("Ill-Conditioned Least-Squares Benchmark: Normal Eq vs CGS vs MGS vs Householder QR", fontsize=13.5, fontweight="bold")
    colors = {"Normal Eq (Chol)": "#64748b", "Classical GS": "#0284c7", "Modified GS": "#d97706", "Householder QR": "#059669"}
    labels = list(colors.keys())
    x = np.arange(len(regimes))
    bw = 0.19

    # Panel A: Relative solution error across 4 regimes
    ax = axes[0, 0]
    for i, m in enumerate(labels):
        vals = [max(1e-16, summary["regimes"][r][m]["sol_err_mean"]) for r in regimes]
        ax.bar(x + (i - 1.5) * bw, vals, bw, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(["Well-Cond\n(κ≈2)", "Vandermonde\n(κ≈1e8)", "Läuchli\n(ε=1e-7)", "Hilbert\n(κ≈1e9)"], fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("Relative Solution Error ||x̂ - x*|| / ||x*|| (log)")
    ax.set_title("A. Least-Squares Solution Accuracy (Lower = Better)")
    ax.legend(fontsize=8, ncol=2, loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Q Orthogonality Loss ||Q^T Q - I||_2
    ax = axes[0, 1]
    qr_labels = ["Classical GS", "Modified GS", "Householder QR"]
    bw3 = 0.25
    for i, m in enumerate(qr_labels):
        vals = [max(1e-16, summary["regimes"][r][m]["orth_err_mean"]) for r in regimes]
        ax.bar(x + (i - 1) * bw3, vals, bw3, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(["Well-Cond", "Vandermonde", "Läuchli", "Hilbert"], fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("Orthogonality Loss ||QᵀQ - I||₂ (log)")
    ax.set_title("B. Factor Q Orthogonality Loss (QR Methods)")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Solution Error vs Condition Number kappa
    ax = axes[1, 0]
    for m in labels:
        ax.loglog(kappas, [max(1e-16, v) for v in summary["kappa_sweep"][m]["sol_err"]],
                  "o-", color=colors[m], lw=2, label=m)
    ax.set_xlabel("Condition Number κ(A) (log)")
    ax.set_ylabel("Relative Solution Error (log)")
    ax.set_title("C. Solution Error Scaling vs Condition Number κ(A)")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.grid(True, alpha=0.25)

    # Panel D: Orthogonality Loss vs Condition Number kappa
    ax = axes[1, 1]
    for m in qr_labels:
        ax.loglog(kappas, [max(1e-16, v) for v in summary["kappa_sweep"][m]["orth_err"]],
                  "s-", color=colors[m], lw=2, label=m)
    ax.set_xlabel("Condition Number κ(A) (log)")
    ax.set_ylabel("||QᵀQ - I||₂ (log)")
    ax.set_title("D. Orthogonality Breakdown vs κ(A) (CGS vs MGS vs HH)")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.grid(True, alpha=0.25)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P03 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
