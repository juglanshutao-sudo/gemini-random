import csv, gc, json, os, platform, time
from pathlib import Path
import numpy as np
import scipy
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.logm_solvers import SOLVERS, make_spd_matrix

SEEDS = [11, 23, 37, 53, 71]
SIZES = [16, 32, 48, 64]
KAPPAS = [1e1, 1e3, 1e5]
REPEATS = 5

def time_median(fn, A, repeats: int = REPEATS):
    fn(A)  # warmup
    times = []
    res = None
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            res = fn(A)
            t1 = time.perf_counter()
            times.append((t1 - t0) * 1000.0)
    finally:
        gc.enable()
    return float(np.median(times)), res

def run():
    base = Path(__file__).resolve().parent.parent
    (base / "data").mkdir(exist_ok=True)
    (base / "assets").mkdir(exist_ok=True)
    records = []
    solver_names = list(SOLVERS.keys())
    order_rng = np.random.default_rng(20263601)

    for kappa in KAPPAS:
        for seed in SEEDS:
            rng = np.random.default_rng(seed + int(np.log10(kappa)) * 100)
            A, L_exact = make_spd_matrix(32, kappa, rng)
            ref_norm = float(np.linalg.norm(L_exact, "fro"))
            order = list(solver_names)
            order_rng.shuffle(order)
            for name in order:
                ms, L = time_median(SOLVERS[name], A)
                err = float(np.linalg.norm(L - L_exact, "fro") / max(ref_norm, 1e-15))
                records.append({"sweep": "cond", "n": 32, "kappa": kappa, "seed": seed, "solver": name, "time_ms": round(ms, 5), "rel_err": err})

    for n in SIZES:
        for seed in SEEDS:
            rng = np.random.default_rng(seed * 17 + n)
            A, L_exact = make_spd_matrix(n, 1e3, rng)
            ref_norm = float(np.linalg.norm(L_exact, "fro"))
            order = list(solver_names)
            order_rng.shuffle(order)
            for name in order:
                ms, L = time_median(SOLVERS[name], A)
                err = float(np.linalg.norm(L - L_exact, "fro") / max(ref_norm, 1e-15))
                records.append({"sweep": "size", "n": n, "kappa": 1e3, "seed": seed, "solver": name, "time_ms": round(ms, 5), "rel_err": err})

    payload = {
        "metadata": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
            "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
            "seeds": SEEDS,
            "sizes": SIZES,
            "kappas": KAPPAS,
            "repeats": REPEATS,
            "inv_scale_tol": 0.25,
            "reference": "exact analytical Q diag(log(lambda)) Q^T",
        },
        "records": records,
    }
    (base / "data" / "benchmark_results.json").write_text(json.dumps(payload, indent=2))
    with (base / "data" / "benchmark_raw.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["sweep", "n", "kappa", "seed", "solver", "time_ms", "rel_err"])
        w.writeheader()
        w.writerows(records)
    plot(records, base / "assets" / "benchmark.png")

def med_iqr(vals, floor: float = 1e-16):
    m = float(np.median(vals))
    q1, q3 = np.percentile(vals, [25, 75])
    lo = max(0.0, m - max(float(q1), floor))
    hi = max(0.0, float(q3) - m)
    return m, lo, hi

def plot(records, out_path):
    styles = {
        "ISS-Pade [4/4]": ("#0072B2", "o", "-"),
        "ISS-Gregory (10)": ("#D55E00", "s", "--"),
        "Direct Gauss-Leg (12)": ("#CC79A7", "D", ":"),
        "Spectral eigh": ("#009E73", "^", "-"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=180)
    fig.suptitle("Principal Matrix Logarithm Benchmark — Median ± IQR (5 Seeds, 5 Repeats)", fontsize=14, fontweight="bold", y=0.97)

    ax = axes[0, 0]
    for name, (c, mk, ls) in styles.items():
        ys, lo, hi = [], [], []
        for k in KAPPAS:
            vs = [max(r["rel_err"], 1e-16) for r in records if r["sweep"] == "cond" and r["kappa"] == k and r["solver"] == name]
            m, d1, d2 = med_iqr(vs)
            ys.append(m); lo.append(d1); hi.append(d2)
        ax.errorbar(KAPPAS, ys, yerr=[lo, hi], color=c, marker=mk, linestyle=ls, linewidth=2, markersize=6.5, capsize=3, label=name)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_title(r"A. Relative Error $\|\hat{L} - L_{\mathrm{exact}}\|_F / \|L_{\mathrm{exact}}\|_F$ vs $\kappa(A)$ ($N=32$)")
    ax.set_xlabel(r"Condition Number $\kappa(A)$ (log)"); ax.set_ylabel("Relative Frobenius Error (log)")
    ax.grid(True, alpha=0.25)

    ax = axes[0, 1]
    for name, (c, mk, ls) in styles.items():
        ys, lo, hi = [], [], []
        for n in SIZES:
            vs = [r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == name]
            m, d1, d2 = med_iqr(vs, floor=1e-6)
            ys.append(m); lo.append(d1); hi.append(d2)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=c, marker=mk, linestyle=ls, linewidth=2, markersize=6.5, capsize=3)
    ax.set_yscale("log"); ax.set_xticks(SIZES)
    ax.set_title(r"B. Wall-Time Scaling vs Matrix Dimension $N$ ($\kappa = 10^3$)")
    ax.set_xlabel("Dimension $N$"); ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 0]
    for name, (c, mk, ls) in styles.items():
        if name == "ISS-Pade [4/4]":
            continue
        ys, lo, hi = [], [], []
        for n in SIZES:
            base_map = {r["seed"]: r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == "ISS-Pade [4/4]"}
            sp = [base_map[r["seed"]] / r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == name]
            m, d1, d2 = med_iqr(sp, floor=1e-6)
            ys.append(m); lo.append(d1); hi.append(d2)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=c, marker=mk, linestyle=ls, linewidth=2, markersize=6.5, capsize=3)
    ax.axhline(1.0, color="#333333", linestyle="--", linewidth=1.2)
    ax.set_yscale("log"); ax.set_xticks(SIZES)
    ax.set_title(r"C. Paired Speedup Over ISS-Pade [4/4] ($\kappa = 10^3$)")
    ax.set_xlabel("Dimension $N$"); ax.set_ylabel(r"Speedup Factor ($\times$, log)")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "ISS-Pade [4/4]": (-10, 14),
        "ISS-Gregory (10)": (-10, 32),
        "Direct Gauss-Leg (12)": (-10, -16),
        "Spectral eigh": (10, 10),
    }
    aligns = {"ISS-Pade [4/4]": "right", "ISS-Gregory (10)": "right", "Direct Gauss-Leg (12)": "right", "Spectral eigh": "left"}
    for name, (c, mk, _) in styles.items():
        sub = [r for r in records if r["sweep"] == "cond" and r["kappa"] == 1e5 and r["solver"] == name]
        xs = [r["time_ms"] for r in sub]
        ys = [max(r["rel_err"], 1e-16) for r in sub]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        dx, dy = offsets[name]
        ax.annotate(name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points", ha=aligns[name], fontsize=8.5, fontweight="bold", color=c)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.margins(x=0.18, y=0.22)
    ax.set_title(r"D. Speed vs Accuracy Pareto ($N=32, \kappa=10^5$)")
    ax.set_xlabel("Wall Time (ms, log)"); ax.set_ylabel("Relative Frobenius Error (log)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.93), frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)

if __name__ == "__main__":
    run()
