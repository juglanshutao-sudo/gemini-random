import csv, gc, json, os, platform, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.nmf_solvers import SOLVERS, make_nmf_problem

SEEDS = [11, 23, 37, 53, 71]
RANKS = [4, 8, 16]
ITERS = 80

def run():
    base = Path(__file__).resolve().parent.parent
    (base / "data").mkdir(exist_ok=True)
    (base / "assets").mkdir(exist_ok=True)
    records = []
    conv_r8 = {name: [] for name in SOLVERS}

    for rank in RANKS:
        for seed in SEEDS:
            rng = np.random.default_rng(seed * 41 + rank)
            X, W0, H0 = make_nmf_problem(120, 90, rank, 0.05, rng)
            order = list(SOLVERS.keys())
            rng.shuffle(order)
            for name in order:
                SOLVERS[name](X, W0, H0, 10)  # warmup
                gc.collect(); gc.disable()
                try:
                    t0 = time.perf_counter()
                    W, H, hist = SOLVERS[name](X, W0, H0, ITERS)
                    t1 = time.perf_counter()
                finally:
                    gc.enable()
                records.append({
                    "rank": rank, "seed": seed, "solver": name,
                    "final_err": hist[-1], "time_ms": round((t1 - t0) * 1000.0, 4),
                    "sparsity_H": float(np.mean(H < 1e-6)),
                })
                if rank == 8:
                    conv_r8[name].append(hist)

    payload = {
        "metadata": {"python": platform.python_version(), "numpy": np.__version__, "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"), "iters": ITERS, "seeds": SEEDS},
        "records": records,
    }
    (base / "data" / "benchmark_results.json").write_text(json.dumps(payload, indent=2))
    with (base / "data" / "benchmark_raw.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["rank", "seed", "solver", "final_err", "time_ms", "sparsity_H"])
        w.writeheader(); w.writerows(records)
    plot(records, conv_r8, base / "assets" / "benchmark.png")

def plot(records, conv_r8, out_path):
    styles = {
        "Multiplicative (MU)": ("#D55E00", "o", "-"),
        "HALS (Coord. Descent)": ("#009E73", "^", "-"),
        "Projected ALS": ("#0072B2", "s", "-"),
        "Projected Grad. (PGD)": ("#CC79A7", "D", "--"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=180)
    fig.suptitle(f"Non-Negative Matrix Factorization (NMF) Benchmark — Median ± IQR (5 Seeds, {ITERS} Iters)", fontsize=14, fontweight="bold", y=0.97)

    # Panel A: Convergence at r=8
    ax = axes[0, 0]
    it = np.arange(1, ITERS + 1)
    for name, (c, mk, ls) in styles.items():
        A = np.vstack(conv_r8[name])
        m = np.median(A, axis=0); q1 = np.percentile(A, 25, axis=0); q3 = np.percentile(A, 75, axis=0)
        ax.plot(it, m, color=c, marker=mk, linestyle=ls, markevery=10, linewidth=2, label=name)
        ax.fill_between(it, q1, q3, color=c, alpha=0.14)
    ax.set_yscale("log")
    ax.set_title(r"A. Convergence Curve $\|X - WH\|_F / \|X\|_F$ ($r = 8$)")
    ax.set_xlabel("Iteration"); ax.set_ylabel("Relative Frobenius Error (log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Final Error across ranks
    ax = axes[0, 1]
    x = np.arange(len(RANKS)); width = 0.19
    for idx, (name, (c, _, _)) in enumerate(styles.items()):
        ys, lo, hi = [], [], []
        for r in RANKS:
            vs = [rec["final_err"] for rec in records if rec["rank"] == r and rec["solver"] == name]
            m = float(np.median(vs)); q1, q3 = np.percentile(vs, [25, 75])
            ys.append(m); lo.append(min(max(0, m - q1), m * 0.8)); hi.append(max(0, q3 - m))
        ax.bar(x + (idx - 1.5) * width, ys, width, yerr=[lo, hi], color=c, capsize=3, alpha=0.9)
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels([f"r = {r}" for r in RANKS])
    ax.set_title("B. Final Relative Error Across Target Ranks")
    ax.set_ylabel("Relative Frobenius Error (log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel C: Wall time across ranks
    ax = axes[1, 0]
    for name, (c, mk, ls) in styles.items():
        ys, lo, hi = [], [], []
        for r in RANKS:
            vs = [rec["time_ms"] for rec in records if rec["rank"] == r and rec["solver"] == name]
            m = float(np.median(vs)); q1, q3 = np.percentile(vs, [25, 75])
            ys.append(m); lo.append(min(max(0, m - q1), m * 0.8)); hi.append(max(0, q3 - m))
        ax.errorbar(RANKS, ys, yerr=[lo, hi], color=c, marker=mk, linestyle=ls, linewidth=2, markersize=6.5, capsize=3)
    ax.set_xticks(RANKS)
    ax.set_title(f"C. Wall Time vs Rank ({ITERS} Iterations)")
    ax.set_xlabel("Target Rank $r$"); ax.set_ylabel("Wall Time (ms)")
    ax.grid(True, alpha=0.25)

    # Panel D: Pareto at r=16
    ax = axes[1, 1]
    offsets = {"Multiplicative (MU)": (8, 6), "HALS (Coord. Descent)": (-80, 10), "Projected ALS": (8, -14), "Projected Grad. (PGD)": (8, 8)}
    for name, (c, mk, _) in styles.items():
        sub = [rec for rec in records if rec["rank"] == 16 and rec["solver"] == name]
        xs = [rec["time_ms"] for rec in sub]; ys = [rec["final_err"] for rec in sub]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        dx, dy = offsets[name]
        ax.annotate(name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points", fontsize=8.5, fontweight="bold", color=c)
    ax.set_yscale("log")
    ax.set_title("D. Speed vs Reconstruction Error Pareto ($r = 16$)")
    ax.set_xlabel("Wall Time (ms)"); ax.set_ylabel("Final Relative Error (log)")
    ax.grid(True, alpha=0.25)

    handles, labels_l = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels_l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.93), frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)

if __name__ == "__main__":
    run()
