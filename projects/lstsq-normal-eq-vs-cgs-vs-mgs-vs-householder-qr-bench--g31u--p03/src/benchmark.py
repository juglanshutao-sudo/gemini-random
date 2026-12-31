import json
import time
from pathlib import Path
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from qr_lstsq import qr_cgs, qr_householder, qr_mgs, solve_mgs_augmented, solve_normal_eq, solve_via_qr


def make_problem(regime: str, seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    m, n = 40, 10
    if regime == "well_conditioned":
        A = rng.standard_normal((m, n))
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
    x_true = rng.standard_normal(n)
    b = A @ x_true
    # Orthogonal residual noise of magnitude 1e-4 so x_true remains exact LS solution
    Q_full, _ = np.linalg.qr(A, mode="complete")
    if m > n:
        r_vec = Q_full[:, n:] @ rng.standard_normal(m - n)
        r_vec = r_vec / max(1e-12, float(np.linalg.norm(r_vec))) * 1e-4 * float(np.linalg.norm(b))
        b = b + r_vec
    return A, b, x_true


def make_kappa_matrix(kappa: float, seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """V2 fix (R1 #13): include orthogonal residual 1e-4 matching make_problem."""
    rng = np.random.default_rng(seed)
    m, n = 40, 10
    U, _ = np.linalg.qr(rng.standard_normal((m, m)))
    V, _ = np.linalg.qr(rng.standard_normal((n, n)))
    s = np.geomspace(1.0, 1.0 / kappa, n)
    A = U[:, :n] @ np.diag(s) @ V.T
    x_true = rng.standard_normal(n)
    b = A @ x_true
    r_vec = U[:, n:] @ rng.standard_normal(m - n)
    r_vec = r_vec / max(1e-12, float(np.linalg.norm(r_vec))) * 1e-4 * float(np.linalg.norm(b))
    b = b + r_vec
    return A, b, x_true


def run_benchmark() -> Dict:
    regimes = ["well_conditioned", "vandermonde", "lauchli_1e7", "hilbert_tall"]
    methods = ["Normal Eq (Chol)", "CGS QR", "MGS (Q^T b)", "MGS (Aug [A|b])", "Householder QR"]
    n_seeds = 8
    out: Dict = {"regimes": {}, "kappa_sweep": [], "meta": {"n_seeds": n_seeds, "m_default": 40, "n": 10, "m_lauchli": 11}}

    for reg in regimes:
        per = {m: [] for m in methods}
        conds = []
        for s in range(n_seeds):
            A, b, x_true = make_problem(reg, 500 + s)
            conds.append(float(np.linalg.cond(A)))
            xnorm = float(np.linalg.norm(x_true))

            t0 = time.perf_counter()
            x_ne, ok_ne = solve_normal_eq(A, b)
            t_ne = (time.perf_counter() - t0) * 1000.0
            err_ne = float(np.linalg.norm(x_ne - x_true) / xnorm) if ok_ne else float("nan")
            per["Normal Eq (Chol)"].append({"sol_err": err_ne, "orth_err": float("nan"), "time_ms": t_ne, "chol_ok": ok_ne})

            for name, fn in [
                ("CGS QR", lambda: solve_via_qr(A, b, qr_cgs)),
                ("MGS (Q^T b)", lambda: solve_via_qr(A, b, qr_mgs)),
                ("MGS (Aug [A|b])", lambda: solve_mgs_augmented(A, b)),
                ("Householder QR", lambda: solve_via_qr(A, b, qr_householder)),
            ]:
                t0 = time.perf_counter()
                x_hat, oerr = fn()
                t_ms = (time.perf_counter() - t0) * 1000.0
                per[name].append({
                    "sol_err": float(np.linalg.norm(x_hat - x_true) / xnorm),
                    "orth_err": oerr,
                    "time_ms": t_ms,
                    "chol_ok": True,
                })

        out["regimes"][reg] = {"cond_mean": float(np.mean(conds)), "methods": {}}
        for m, rows in per.items():
            svals = [r["sol_err"] for r in rows if np.isfinite(r["sol_err"])]
            ovals = [r["orth_err"] for r in rows if np.isfinite(r["orth_err"])]
            out["regimes"][reg]["methods"][m] = {
                "sol_err_mean": float(np.mean(svals)) if svals else None,
                "sol_err_std": float(np.std(svals)) if svals else None,
                "orth_err_mean": float(np.mean(ovals)) if ovals else None,
                "orth_err_std": float(np.std(ovals)) if ovals else None,
                "time_ms_mean": float(np.mean([r["time_ms"] for r in rows])),
                "chol_ok_rate": float(np.mean([1.0 if r["chol_ok"] else 0.0 for r in rows])),
            }

    kappas = [1e1, 1e3, 1e5, 1e7, 1e9, 1e11]
    for kap in kappas:
        row: Dict = {"kappa": kap}
        for name in methods:
            errs, oerrs, oks = [], [], []
            for s in range(n_seeds):
                A, b, xt = make_kappa_matrix(kap, 700 + s)
                if name == "Normal Eq (Chol)":
                    xh, ok = solve_normal_eq(A, b)
                    oks.append(ok)
                    if ok:
                        errs.append(float(np.linalg.norm(xh - xt) / np.linalg.norm(xt)))
                elif name == "MGS (Aug [A|b])":
                    xh, oe = solve_mgs_augmented(A, b)
                    errs.append(float(np.linalg.norm(xh - xt) / np.linalg.norm(xt)))
                    oerrs.append(oe)
                else:
                    qfn = qr_cgs if name == "CGS QR" else (qr_mgs if name == "MGS (Q^T b)" else qr_householder)
                    xh, oe = solve_via_qr(A, b, qfn)
                    errs.append(float(np.linalg.norm(xh - xt) / np.linalg.norm(xt)))
                    oerrs.append(oe)
            row[name] = {
                "sol_err_mean": float(np.mean(errs)) if errs else None,
                "sol_err_std": float(np.std(errs)) if errs else None,
                "orth_err_mean": float(np.mean(oerrs)) if oerrs else None,
                "orth_err_std": float(np.std(oerrs)) if oerrs else None,
                "chol_ok_rate": float(np.mean(oks)) if oks else 1.0,
            }
        out["kappa_sweep"].append(row)
    return out


def plot_benchmark(res: Dict, out_path: Path) -> None:
    plt.rcParams.update({"font.size": 9.2, "axes.edgecolor": "#cbd5e1"})
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.4), dpi=160)
    methods = ["Normal Eq (Chol)", "CGS QR", "MGS (Q^T b)", "MGS (Aug [A|b])", "Householder QR"]
    colors = ["#dc2626", "#d97706", "#7c3aed", "#2563eb", "#059669"]
    regimes = ["well_conditioned", "vandermonde", "lauchli_1e7", "hilbert_tall"]
    rlabels = []
    for r, base_lbl in zip(regimes, ["Well-Cond", "Vandermonde", "Läuchli (m=11)", "Hilbert Tall"]):
        cval = res["regimes"][r]["cond_mean"]
        rlabels.append(f"{base_lbl}\n(κ≈{cval:.1e})")
    x = np.arange(len(regimes))
    w = 0.16
    eps_mach = np.finfo(float).eps

    # Panel A: Relative Solution Error across 4 Regimes (mark Chol failure explicitly!)
    ax = axes[0, 0]
    for i, (m, c) in enumerate(zip(methods, colors)):
        ys, es = [], []
        for r in regimes:
            d = res["regimes"][r]["methods"][m]
            v = d["sol_err_mean"]
            sd = d["sol_err_std"] or 0.0
            ys.append(max(eps_mach, v) if v is not None else np.nan)
            es.append(min(sd, (v - eps_mach) * 0.9) if (v is not None and v > eps_mach) else 0.0)
        bars = ax.bar(x + (i - 2.0) * w, np.nan_to_num(ys, nan=0.0), width=w, yerr=es, capsize=2, color=c, label=m, alpha=0.9)
        for j, r in enumerate(regimes):
            d = res["regimes"][r]["methods"][m]
            if d["sol_err_mean"] is None:
                ax.text(bars[j].get_x() + bars[j].get_width() / 2.0, 1e-14, "Chol\nFAIL", ha="center", va="bottom", fontsize=6.8, color="#dc2626", fontweight="bold", rotation=90)
    ax.axhline(eps_mach, color="#475569", ls=":", lw=1.0, label="ε_mach")
    ax.set_yscale("log")
    ax.set_ylim(1e-16, 1e5)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=8.3)
    ax.set_ylabel("Relative Solution Error ||x̂ - x*|| / ||x*||")
    ax.set_title("A. Solution Error Across 4 Regimes (r=1e-4, n=8 seeds)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=6, frameon=True, fontsize=8.3)

    # Panel B: Orthogonality Loss ||Q^T Q - I||_F
    ax = axes[0, 1]
    qr_methods = ["CGS QR", "MGS (Q^T b)", "MGS (Aug [A|b])", "Householder QR"]
    qr_colors = ["#d97706", "#7c3aed", "#2563eb", "#059669"]
    w2 = 0.19
    for i, (m, c) in enumerate(zip(qr_methods, qr_colors)):
        ys = [max(eps_mach, res["regimes"][r]["methods"][m]["orth_err_mean"]) for r in regimes]
        es = [min(res["regimes"][r]["methods"][m]["orth_err_std"] or 0.0, (ys[j] - eps_mach) * 0.9) for j in range(len(regimes))]
        ax.bar(x + (i - 1.5) * w2, ys, width=w2, yerr=es, capsize=2, color=c, label=m, alpha=0.9)
    ax.axhline(eps_mach, color="#475569", ls=":", lw=1.0)
    ax.set_yscale("log")
    ax.set_ylim(1e-16, 1e2)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=8.3)
    ax.set_ylabel("||QᵀQ - I||_F (log, mean ± SD)")
    ax.set_title("B. Orthogonality Loss Across Regimes (n=8 seeds)")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Solution Error vs Condition Number κ (with theoretical slopes & Chol fail marker)
    ax = axes[1, 0]
    ks = np.array([row["kappa"] for row in res["kappa_sweep"]])
    for m, c, mk in zip(methods, colors, ["x", "o", "v", "s", "^"]):
        xs_v, ys_v, lo_v, hi_v = [], [], [], []
        for row in res["kappa_sweep"]:
            d = row[m]
            if d["sol_err_mean"] is not None:
                v = max(eps_mach, d["sol_err_mean"])
                sd = d["sol_err_std"] or 0.0
                xs_v.append(row["kappa"])
                ys_v.append(v)
                lo_v.append(max(eps_mach, v - sd))
                hi_v.append(v + sd)
        ax.plot(xs_v, ys_v, marker=mk, color=c, lw=1.9, label=m)
        ax.fill_between(xs_v, lo_v, hi_v, color=c, alpha=0.12)
    # Theoretical slopes
    ax.plot(ks, eps_mach * ks, color="#94a3b8", ls="--", lw=1.0, label="O(κ·ε)")
    ax.plot(ks[:5], eps_mach * (ks[:5] ** 2) * 1e-4, color="#cbd5e1", ls="-.", lw=1.0, label="O(κ²·ε·r)")
    ax.annotate("Chol fails κ≥1e9", (1e9, 1e-2), xytext=(1e6, 1e2), arrowprops=dict(arrowstyle="->", color="#dc2626"), fontsize=8, color="#dc2626", fontweight="bold")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Condition Number κ(A)")
    ax.set_ylabel("Relative Solution Error (log)")
    ax.set_title("C. Solution Accuracy Scaling vs κ(A) (r=1e-4, n=8)")
    ax.legend(fontsize=7.3, loc="upper left", ncol=2)
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: Orthogonality Loss vs κ(A)
    ax = axes[1, 1]
    for m, c, mk in zip(qr_methods, qr_colors, ["o", "v", "s", "^"]):
        ys = np.array([max(eps_mach, row[m]["orth_err_mean"]) for row in res["kappa_sweep"]])
        sds = np.array([row[m]["orth_err_std"] or 0.0 for row in res["kappa_sweep"]])
        ax.plot(ks, ys, marker=mk, color=c, lw=1.9, label=m)
        ax.fill_between(ks, np.maximum(eps_mach, ys - sds), ys + sds, color=c, alpha=0.12)
    ax.plot(ks, eps_mach * ks, color="#94a3b8", ls="--", lw=1.0, label="O(κ·ε)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Condition Number κ(A)")
    ax.set_ylabel("||QᵀQ - I||_F (log)")
    ax.set_title("D. Orthogonality Loss Scaling vs κ(A) (n=8 seeds)")
    ax.legend(fontsize=7.8, loc="upper left")
    ax.grid(True, which="both", alpha=0.25)

    fig.suptitle("Ill-Conditioned Least Squares: Normal Eq vs CGS vs MGS (Qᵀb & Aug) vs Householder QR (V2)", fontsize=12.0, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent
    res = run_benchmark()
    (base / "results").mkdir(parents=True, exist_ok=True)
    (base / "results" / "benchmark_summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    plot_benchmark(res, base / "assets" / "benchmark.png")
    print("P03 V2 benchmark completed.")
