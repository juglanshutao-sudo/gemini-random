import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from rowaction import cyclic_kaczmarz, randomized_kaczmarz, block_kaczmarz, cimmino_solve


def make_system(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    m, n = 160, 40
    if regime == "gaussian_iid":
        A = rng.normal(0.0, 1.0, size=(m, n))
    elif regime == "coherent_rows":
        # Adjacent rows strongly correlated -> cyclic Kaczmarz stalls
        base = rng.normal(0.0, 1.0, size=(m, n))
        A = np.zeros_like(base)
        A[0] = base[0]
        for i in range(1, m):
            A[i] = 0.92 * A[i - 1] + 0.08 * base[i]
    elif regime == "hetero_norms":
        A = rng.normal(0.0, 1.0, size=(m, n))
        scales = np.geomspace(1e-2, 1e2, m)
        rng.shuffle(scales)
        A = A * scales[:, None]
    elif regime == "noisy_inconsistent":
        A = rng.normal(0.0, 1.0, size=(m, n))
    else:
        raise ValueError(regime)
    x_true = rng.normal(0.0, 1.0, size=n)
    b = A @ x_true
    if regime == "noisy_inconsistent":
        b = b + rng.normal(0.0, 0.05, size=m)
    return A, b, x_true


def run_benchmark():
    tol = 1e-6
    max_sweeps = 200
    n_seeds = 6
    regimes = ["gaussian_iid", "coherent_rows", "hetero_norms", "noisy_inconsistent"]
    methods = [
        ("Cyclic Kaczmarz", lambda A, b, s: cyclic_kaczmarz(A, b, tol, max_sweeps)),
        ("Randomized Kaczmarz", lambda A, b, s: randomized_kaczmarz(A, b, tol, max_sweeps, seed=s)),
        ("Block Kaczmarz (b=8)", lambda A, b, s: block_kaczmarz(A, b, 8, tol, max_sweeps, seed=s)),
        ("Cimmino", lambda A, b, s: cimmino_solve(A, b, 1.8, tol, max_sweeps)),
    ]
    summary = {"tol": tol, "max_sweeps": max_sweeps, "n_seeds": n_seeds, "regimes": {}, "block_sweep": []}
    traces = {}

    for regime in regimes:
        per_m = {m: {"sweeps": [], "final_res": [], "sol_err": [], "time_ms": []} for m, _ in methods}
        for s in range(n_seeds):
            A, b, x_true = make_system(regime, 500 + s)
            x_norm = float(np.linalg.norm(x_true))
            for label, fn in methods:
                t0 = time.perf_counter()
                x, sw, hist, _ = fn(A, b, s)
                t1 = time.perf_counter()
                per_m[label]["sweeps"].append(sw)
                per_m[label]["final_res"].append(hist[-1])
                per_m[label]["sol_err"].append(float(np.linalg.norm(x - x_true) / x_norm))
                per_m[label]["time_ms"].append((t1 - t0) * 1000.0)
                if regime == "coherent_rows" and s == 0:
                    traces[label] = hist
        summary["regimes"][regime] = {
            m: {
                "sweeps_mean": float(np.mean(d["sweeps"])),
                "final_res_mean": float(np.mean(d["final_res"])),
                "sol_err_mean": float(np.mean(d["sol_err"])),
                "time_ms_mean": float(np.mean(d["time_ms"])),
            } for m, d in per_m.items()
        }

    # Block size sweep on Gaussian i.i.d.
    A0, b0, _ = make_system("gaussian_iid", 500)
    for bsz in [1, 2, 4, 8, 16]:
        t0 = time.perf_counter()
        _, sw, hist, _ = block_kaczmarz(A0, b0, bsz, tol, max_sweeps, seed=0)
        t1 = time.perf_counter()
        summary["block_sweep"].append({"block_size": bsz, "sweeps": sw, "time_ms": (t1 - t0) * 1000.0})

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark_summary.json").write_text(json.dumps(summary, indent=2))

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    fig.suptitle("Row-Action Projection Solvers: Cyclic vs Randomized vs Block Kaczmarz vs Cimmino", fontsize=13.5, fontweight="bold")
    colors = {"Cyclic Kaczmarz": "#64748b", "Randomized Kaczmarz": "#0284c7", "Block Kaczmarz (b=8)": "#059669", "Cimmino": "#d97706"}
    labels = list(colors.keys())
    x = np.arange(len(regimes))
    bw = 0.19

    # Panel A: Coherent rows convergence trace
    ax = axes[0, 0]
    for m in labels:
        ax.semilogy(traces[m], label=m, color=colors[m], lw=2)
    ax.axhline(tol, color="black", ls="--", lw=1, label=f"tol={tol:.0e}")
    ax.set_xlabel("Data Sweep (m row projections)")
    ax.set_ylabel("Relative Residual ||Ax - b|| / ||b|| (log)")
    ax.set_title("A. Coherent Rows Convergence (m=160, n=40)")
    ax.legend(fontsize=8.5)
    ax.grid(True, alpha=0.25)

    # Panel B: Sweeps across 4 regimes
    ax = axes[0, 1]
    for i, m in enumerate(labels):
        vals = [summary["regimes"][r][m]["sweeps_mean"] for r in regimes]
        ax.bar(x + (i - 1.5) * bw, vals, bw, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(["Gaussian\ni.i.d.", "Coherent\nRows", "Hetero\nRow Norms", "Noisy\nInconsistent"], fontsize=9)
    ax.set_ylabel("Sweeps to tol=1e-6 (cap=200)")
    ax.set_title("B. Sweeps Required Across 4 Regimes")
    ax.legend(fontsize=8, ncol=2, loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Relative Solution Error across 4 regimes
    ax = axes[1, 0]
    for i, m in enumerate(labels):
        vals = [max(1e-8, summary["regimes"][r][m]["sol_err_mean"]) for r in regimes]
        ax.bar(x + (i - 1.5) * bw, vals, bw, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(["Gaussian", "Coherent", "Hetero Norms", "Noisy"], fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("Relative Solution Error ||x̂ - x*|| / ||x*|| (log)")
    ax.set_title("C. Solution Error Across 4 Regimes (Lower = Better)")
    ax.legend(fontsize=8, ncol=2, loc="upper left")
    ax.grid(axis="y", alpha=0.25)

    # Panel D: Block Size Trade-off
    ax = axes[1, 1]
    bs = [d["block_size"] for d in summary["block_sweep"]]
    sws = [d["sweeps"] for d in summary["block_sweep"]]
    tms = [d["time_ms"] for d in summary["block_sweep"]]
    ax.plot(bs, sws, "o-", color="#059669", lw=2, label="Sweeps")
    ax.set_xlabel("Block Size b")
    ax.set_ylabel("Sweeps to tol=1e-6", color="#059669")
    ax2 = ax.twinx()
    ax2.plot(bs, tms, "s--", color="#0284c7", lw=2, label="Runtime (ms)")
    ax2.set_ylabel("Wall-Clock Time (ms)", color="#0284c7")
    ax.set_title("D. Block Kaczmarz: Sweeps vs Runtime by Block Size")
    ax.grid(True, alpha=0.25)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P04 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
