import json
import time
from pathlib import Path
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from rowaction import block_kaczmarz, cimmino_solve, cyclic_kaczmarz, randomized_kaczmarz


def make_system(regime: str, seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    rng = np.random.default_rng(seed)
    m, n = 160, 40
    if regime == "gaussian_iid":
        A = rng.standard_normal((m, n))
    elif regime == "coherent_rows":
        base = rng.standard_normal((1, n))
        A = 0.85 * base + 0.15 * rng.standard_normal((m, n))
    elif regime == "hetero_row_norms":
        A = rng.standard_normal((m, n))
        scales = np.geomspace(1e-2, 1e2, m)[:, None]
        A = A * scales
    elif regime == "noisy_inconsistent":
        A = rng.standard_normal((m, n))
    else:
        raise ValueError(regime)
    x_true = rng.standard_normal(n)
    b = A @ x_true
    if regime == "noisy_inconsistent":
        b = b + rng.normal(0.0, 0.05, size=m)
    # V2 fix (R1 #18, R2 #13): reference solution is minimum-norm least-squares x_ls
    x_ls = np.linalg.lstsq(A, b, rcond=None)[0]
    min_rel_res = float(np.linalg.norm(A @ x_ls - b) / max(1e-15, float(np.linalg.norm(b))))
    return A, b, x_ls, min_rel_res


def run_benchmark() -> Dict:
    regimes = ["gaussian_iid", "coherent_rows", "hetero_row_norms", "noisy_inconsistent"]
    methods = ["Cyclic Kaczmarz", "Randomized Kaczmarz", "Block Kaczmarz (b=8)", "Relaxed Cimmino"]
    n_seeds = 6
    tol = 1e-6
    max_sweeps = 200
    out: Dict = {"regimes": {}, "traces": {}, "block_sweep": [], "meta": {"n_seeds": n_seeds, "tol": tol, "max_sweeps": max_sweeps}}

    for reg in regimes:
        per = {m: [] for m in methods}
        floors = []
        for s in range(n_seeds):
            A, b, x_ls, min_res = make_system(reg, 900 + s)
            floors.append(min_res)
            xnorm = float(np.linalg.norm(x_ls))
            for name, fn in [
                ("Cyclic Kaczmarz", lambda: cyclic_kaczmarz(A, b, tol, max_sweeps)),
                ("Randomized Kaczmarz", lambda: randomized_kaczmarz(A, b, tol, max_sweeps, seed=s)),
                ("Block Kaczmarz (b=8)", lambda: block_kaczmarz(A, b, 8, tol, max_sweeps, seed=s)),
                ("Relaxed Cimmino", lambda: cimmino_solve(A, b, None, tol, max_sweeps)),
            ]:
                t0 = time.perf_counter()
                xh, sw, hist, ok = fn()
                dt = (time.perf_counter() - t0) * 1000.0
                per[name].append({
                    "sweeps": sw,
                    "final_res": hist[-1],
                    "sol_err_ls": float(np.linalg.norm(xh - x_ls) / xnorm),
                    "time_ms": dt,
                    "conv": ok,
                })
                if reg == "coherent_rows" and s == 0:
                    out["traces"][name] = hist
        out["regimes"][reg] = {
            "min_rel_res_mean": float(np.mean(floors)),
            "methods": {
                m: {
                    "sweeps_mean": float(np.mean([r["sweeps"] for r in rows])),
                    "sweeps_std": float(np.std([r["sweeps"] for r in rows])),
                    "final_res_mean": float(np.mean([r["final_res"] for r in rows])),
                    "sol_err_mean": float(np.mean([r["sol_err_ls"] for r in rows])),
                    "sol_err_std": float(np.std([r["sol_err_ls"] for r in rows])),
                    "time_ms_mean": float(np.mean([r["time_ms"] for r in rows])),
                    "time_ms_std": float(np.std([r["time_ms"] for r in rows])),
                    "conv_rate": float(np.mean([1.0 if r["conv"] else 0.0 for r in rows])),
                }
                for m, rows in per.items()
            },
        }

    # Block-size sweep averaged across n_seeds=6 (V2 fix R3)
    for bsz in [1, 2, 4, 8, 16]:
        sws, tms = [], []
        for s in range(n_seeds):
            A_g, b_g, _, _ = make_system("gaussian_iid", 900 + s)
            t0 = time.perf_counter()
            _, sw, _, _ = block_kaczmarz(A_g, b_g, bsz, tol, max_sweeps, seed=s)
            tms.append((time.perf_counter() - t0) * 1000.0)
            sws.append(sw)
        out["block_sweep"].append({
            "block_size": bsz,
            "sweeps_mean": float(np.mean(sws)),
            "sweeps_std": float(np.std(sws)),
            "time_ms_mean": float(np.mean(tms)),
            "time_ms_std": float(np.std(tms)),
        })
    return out


def plot_benchmark(res: Dict, out_path: Path) -> None:
    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#cbd5e1"})
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.2), dpi=160)
    methods = ["Cyclic Kaczmarz", "Randomized Kaczmarz", "Block Kaczmarz (b=8)", "Relaxed Cimmino"]
    colors = ["#64748b", "#2563eb", "#059669", "#d97706"]
    max_sw = res["meta"]["max_sweeps"]

    # Panel A: Coherent rows residual trace (seed 0)
    ax = axes[0, 0]
    for m, c in zip(methods, colors):
        tr = res["traces"][m]
        ax.plot(np.arange(1, len(tr) + 1), tr, label=m, color=c, lw=2.0)
    ax.axhline(res["meta"]["tol"], color="#dc2626", ls="--", lw=1.0, label="tol=1e-6")
    ax.set_yscale("log")
    ax.set_xlabel("Sweeps (m=160 row projections/sweep)")
    ax.set_ylabel("Relative Residual ||Ax - b|| / ||b||")
    ax.set_title("A. Convergence on Coherent Rows (seed 0)")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, which="both", alpha=0.25)

    # Panel B: Sweeps across 4 regimes (with dashed cap line, ±SD, DNC markers)
    ax = axes[0, 1]
    regimes = ["gaussian_iid", "coherent_rows", "hetero_row_norms", "noisy_inconsistent"]
    rlabels = ["Gaussian\ni.i.d.", "Coherent\nRows", "Hetero\nRow Norms", "Noisy\nInconsistent"]
    x = np.arange(len(regimes))
    w = 0.19
    for i, (m, c) in enumerate(zip(methods, colors)):
        ys = [res["regimes"][r]["methods"][m]["sweeps_mean"] for r in regimes]
        es = [res["regimes"][r]["methods"][m]["sweeps_std"] for r in regimes]
        bars = ax.bar(x + (i - 1.5) * w, ys, width=w, yerr=es, capsize=2.5, color=c, label=m, alpha=0.9)
        for j, r in enumerate(regimes):
            if res["regimes"][r]["methods"][m]["conv_rate"] < 1.0:
                ax.text(bars[j].get_x() + bars[j].get_width() / 2.0, ys[j] + 4, "DNC", ha="center", va="bottom", fontsize=6.8, color="#dc2626", fontweight="bold")
    ax.axhline(max_sw, color="#dc2626", ls="--", lw=1.1, label=f"cap={max_sw}")
    ax.set_ylim(0, max_sw * 1.32)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels)
    ax.set_ylabel("Sweeps (mean ± SD, cap=200)")
    ax.set_title("B. Sweeps to tol=1e-6 Across 4 Regimes (n=6 seeds)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0, 1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=5, frameon=True, fontsize=8.8)

    # Panel C: Solution Error vs x_LS (log scale, ±SD, noisy floor annotated)
    ax = axes[1, 0]
    for i, (m, c) in enumerate(zip(methods, colors)):
        ys = [max(1e-7, res["regimes"][r]["methods"][m]["sol_err_mean"]) for r in regimes]
        es = [min(res["regimes"][r]["methods"][m]["sol_err_std"], (ys[j] - 1e-7) * 0.9) for j, r in enumerate(regimes)]
        ax.bar(x + (i - 1.5) * w, ys, width=w, yerr=es, capsize=2.5, color=c, alpha=0.9)
    floor = res["regimes"]["noisy_inconsistent"]["min_rel_res_mean"]
    ax.annotate(f"Noise floor\nres≈{floor:.3f}", (3.0, 0.08), xytext=(2.15, 0.5), arrowprops=dict(arrowstyle="->", color="#475569"), fontsize=7.8, color="#475569")
    ax.set_yscale("log")
    ax.set_ylim(1e-7, 10.0)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels)
    ax.set_ylabel("||x̂ - x_LS|| / ||x_LS|| (log, mean ± SD)")
    ax.set_title("C. Solution Error Relative to Least-Squares x_LS (n=6)")
    ax.grid(axis="y", alpha=0.25)

    # Panel D: Block Size Trade-off (twin-axis combined legend, 0-based y-axis, exact x-ticks, ±SD)
    ax = axes[1, 1]
    bs = [p["block_size"] for p in res["block_sweep"]]
    sws = [p["sweeps_mean"] for p in res["block_sweep"]]
    sw_sd = [p["sweeps_std"] for p in res["block_sweep"]]
    tms = [p["time_ms_mean"] for p in res["block_sweep"]]
    tm_sd = [p["time_ms_std"] for p in res["block_sweep"]]
    l1 = ax.errorbar(bs, sws, yerr=sw_sd, marker="o", color="#059669", lw=2, capsize=3, label="Sweeps (left axis)")
    ax.set_xticks(bs)
    ax.set_ylim(0, max(sws) * 1.35)
    ax.set_xlabel("Block Size b (tested values)")
    ax.set_ylabel("Sweeps (mean ± SD)", color="#059669")
    ax2 = ax.twinx()
    l2 = ax2.errorbar(bs, tms, yerr=tm_sd, marker="s", color="#2563eb", lw=2, ls="--", capsize=3, label="Runtime ms (right axis)")
    ax2.set_ylim(0, max(tms) * 1.35)
    ax2.set_ylabel("Wall-Clock Runtime (ms, mean ± SD)", color="#2563eb")
    h1, lb1 = ax.get_legend_handles_labels()
    h2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, lb1 + lb2, loc="upper right", fontsize=8)
    ax.set_title("D. Block Kaczmarz: Sweeps vs Wall-Clock Time (n=6 seeds)")
    ax.grid(True, alpha=0.25)

    fig.suptitle("Row-Action Solvers: Cyclic vs Randomized vs Block Kaczmarz vs Relaxed Cimmino (V2)", fontsize=12.0, fontweight="bold", y=0.985)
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
    print("P04 V2 benchmark completed.")
