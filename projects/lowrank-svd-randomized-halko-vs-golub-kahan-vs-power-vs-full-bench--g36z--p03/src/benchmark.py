import csv, gc, json, os, platform, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.svd_engines import ENGINES, make_spectral_matrix

SEEDS = [11, 23, 37, 53, 71]
SIZES = [128, 256, 384, 512]
RANK = 12

def run():
    base = Path(__file__).resolve().parent.parent
    (base / "data").mkdir(exist_ok=True)
    (base / "assets").mkdir(exist_ok=True)
    records = []

    for spec in ["exponential", "algebraic"]:
        for n in SIZES:
            for seed in SEEDS:
                rng = np.random.default_rng(seed * 29 + n + (0 if spec == "exponential" else 999))
                A = make_spectral_matrix(n, n, spec, rng)
                Uref, sref, Vtref = np.linalg.svd(A, full_matrices=False)
                opt_err = float(np.linalg.norm(A - (Uref[:, :RANK] * sref[:RANK]) @ Vtref[:RANK, :], "fro"))
                anorm = float(np.linalg.norm(A, "fro"))
                order = list(ENGINES.keys())
                rng.shuffle(order)
                for name in order:
                    ENGINES[name](A, RANK, np.random.default_rng(seed))  # warmup
                    gc.collect(); gc.disable()
                    try:
                        t0 = time.perf_counter()
                        U, s, Vt = ENGINES[name](A, RANK, np.random.default_rng(seed))
                        t1 = time.perf_counter()
                    finally:
                        gc.enable()
                    rec_err = float(np.linalg.norm(A - (U * s) @ Vt, "fro"))
                    excess_err = max(rec_err - opt_err, 0.0) / anorm
                    records.append({
                        "spectrum": spec, "n": n, "rank": RANK, "seed": seed, "engine": name,
                        "time_ms": round((t1 - t0) * 1000.0, 4),
                        "rel_err": rec_err / anorm,
                        "excess_err": excess_err,
                    })

    payload = {
        "metadata": {"python": platform.python_version(), "numpy": np.__version__, "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"), "rank": RANK, "seeds": SEEDS},
        "records": records,
    }
    (base / "data" / "benchmark_results.json").write_text(json.dumps(payload, indent=2))
    with (base / "data" / "benchmark_raw.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["spectrum", "n", "rank", "seed", "engine", "time_ms", "rel_err", "excess_err"])
        w.writeheader(); w.writerows(records)
    plot(records, base / "assets" / "benchmark.png")

def med_iqr(vs):
    m = float(np.median(vs)); q1, q3 = np.percentile(vs, [25, 75])
    return m, min(max(0.0, m - q1), m * 0.85), max(0.0, q3 - m)

def plot(records, out_path):
    styles = {
        "Halko rSVD (q=0)": ("#0072B2", "o", "-"),
        "Halko Power (q=2)": ("#009E73", "^", "-"),
        "Golub-Kahan Lanczos": ("#CC79A7", "D", "-"),
        "Full np.linalg.svd": ("#D55E00", "s", "--"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=180)
    fig.suptitle(f"Truncated Low-Rank SVD Benchmark (k = {RANK}) — Median ± IQR (5 Seeds)", fontsize=14, fontweight="bold", y=0.97)

    # Panel A: Wall time vs N (algebraic)
    ax = axes[0, 0]
    for name, (c, mk, ls) in styles.items():
        ys, lo, hi = [], [], []
        for n in SIZES:
            vs = [r["time_ms"] for r in records if r["spectrum"] == "algebraic" and r["n"] == n and r["engine"] == name]
            m, d1, d2 = med_iqr(vs); ys.append(m); lo.append(d1); hi.append(d2)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=c, marker=mk, linestyle=ls, linewidth=2, markersize=6.5, capsize=3, label=name)
    ax.set_yscale("log"); ax.set_xticks(SIZES)
    ax.set_title(r"A. Wall-Time Scaling vs Matrix Size $N$ (Algebraic Spectrum)")
    ax.set_xlabel("Dimension $N$"); ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Paired Speedup over Full SVD
    ax = axes[0, 1]
    for name, (c, mk, ls) in styles.items():
        if name == "Full np.linalg.svd":
            continue
        ys, lo, hi = [], [], []
        for n in SIZES:
            fmap = {r["seed"]: r["time_ms"] for r in records if r["spectrum"] == "algebraic" and r["n"] == n and r["engine"] == "Full np.linalg.svd"}
            sp = [fmap[r["seed"]] / r["time_ms"] for r in records if r["spectrum"] == "algebraic" and r["n"] == n and r["engine"] == name]
            m, d1, d2 = med_iqr(sp); ys.append(m); lo.append(d1); hi.append(d2)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=c, marker=mk, linestyle=ls, linewidth=2, markersize=6.5, capsize=3)
    ax.axhline(1.0, color="#333333", linestyle="--", linewidth=1.2)
    ax.set_yscale("log"); ax.set_xticks(SIZES)
    ax.set_title("B. Paired Speedup Over Full np.linalg.svd")
    ax.set_xlabel("Dimension $N$"); ax.set_ylabel(r"Speedup Factor ($	imes$, log)")
    ax.grid(True, alpha=0.25)

    # Panel C: Excess error vs optimal rank-k (N=512, exp vs alg)
    ax = axes[1, 0]
    specs = ["exponential", "algebraic"]
    x = np.arange(2); width = 0.22
    non_full = [n for n in styles if n != "Full np.linalg.svd"]
    for idx, name in enumerate(non_full):
        c = styles[name][0]
        ys, lo, hi = [], [], []
        for sp in specs:
            vs = [max(r["excess_err"], 1e-16) for r in records if r["spectrum"] == sp and r["n"] == 512 and r["engine"] == name]
            m, d1, d2 = med_iqr(vs); ys.append(m); lo.append(d1); hi.append(d2)
        ax.bar(x + (idx - 1) * width, ys, width, yerr=[lo, hi], color=c, capsize=3, alpha=0.9)
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(["Exponential Decay", "Algebraic Decay ($1/i$)"])
    ax.set_title(r"C. Excess Error Over Optimal Rank-$k$ ($N=512$)")
    ax.set_ylabel(r"$(\|A - \hat{A}_k\|_F - \|A - A_k^*\|_F) / \|A\|_F$ (log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel D: Pareto at N=512, algebraic
    ax = axes[1, 1]
    offsets = {"Halko rSVD (q=0)": (8, -12), "Halko Power (q=2)": (8, 8), "Golub-Kahan Lanczos": (8, -14), "Full np.linalg.svd": (-110, 8)}
    for name, (c, mk, _) in styles.items():
        sub = [r for r in records if r["spectrum"] == "algebraic" and r["n"] == 512 and r["engine"] == name]
        xs = [r["time_ms"] for r in sub]; ys = [max(r["excess_err"], 1e-16) for r in sub]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        dx, dy = offsets[name]
        ax.annotate(name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points", fontsize=8.5, fontweight="bold", color=c)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_title(r"D. Speed vs Excess Error Pareto ($N=512$, Algebraic)")
    ax.set_xlabel("Wall Time (ms, log)"); ax.set_ylabel("Excess Error (log)")
    ax.grid(True, alpha=0.25)

    handles, labels_l = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels_l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.93), frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)

if __name__ == "__main__":
    run()
