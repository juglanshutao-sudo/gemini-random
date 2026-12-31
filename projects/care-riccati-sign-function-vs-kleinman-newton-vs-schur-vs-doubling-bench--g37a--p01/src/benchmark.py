import csv, gc, json, os, platform, time
import numpy as np
import scipy
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.care_solvers import SOLVERS, make_care_problem, care_residual

SEEDS = [11, 23, 37, 53, 71]
SIZES = [8, 16, 24, 32]
SCALES = [1.0, 10.0, 100.0]
REPEATS = 7


def time_solver(fn, A, G, Q):
    fn(A, G, Q)  # warmup
    times = []
    X = None
    for _ in range(REPEATS):
        gc.disable()
        t0 = time.perf_counter()
        X = fn(A, G, Q)
        t1 = time.perf_counter()
        gc.enable()
        times.append((t1 - t0) * 1000.0)
    return float(np.median(times)), float(np.percentile(times, 75) - np.percentile(times, 25)), care_residual(A, G, Q, X)


def run_benchmark():
    records = []
    names = list(SOLVERS.keys())
    rng = np.random.default_rng(2026)

    for n in SIZES:
        for seed in SEEDS:
            A, B, Q, R, G = make_care_problem(n, scale=10.0, seed=seed)
            order = list(names)
            rng.shuffle(order)
            for name in order:
                t_ms, t_iqr, res = time_solver(SOLVERS[name], A, G, Q)
                records.append({"sweep": "size", "n": n, "scale": 10.0, "seed": seed, "solver": name, "time_ms": t_ms, "time_iqr_ms": t_iqr, "residual": res})

    for sc in SCALES:
        for seed in SEEDS:
            A, B, Q, R, G = make_care_problem(24, scale=sc, seed=seed)
            order = list(names)
            rng.shuffle(order)
            for name in order:
                t_ms, t_iqr, res = time_solver(SOLVERS[name], A, G, Q)
                records.append({"sweep": "scale", "n": 24, "scale": sc, "seed": seed, "solver": name, "time_ms": t_ms, "time_iqr_ms": t_iqr, "residual": res})

    os.makedirs("data", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    meta = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "matplotlib": matplotlib.__version__,
        "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
        "seeds": SEEDS,
        "sizes": SIZES,
        "scales": SCALES,
        "repeats": REPEATS,
        "sda_gamma": "adaptive ||A||_F / sqrt(n)",
        "residual_norm": "backward_error",
    }
    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": meta, "records": records}, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P01 CARE V2 benchmark complete: {len(records)} records")


def med_iqr(vals):
    a = np.asarray(vals, dtype=float)
    q25, q50, q75 = np.percentile(a, [25, 50, 75])
    return q50, max(0.0, q50 - q25), max(0.0, q75 - q50)


def plot_results(records):
    styles = {
        "Hamiltonian Schur": ("#0072B2", "o", "-"),
        "Matrix Sign": ("#D55E00", "s", "--"),
        "Kleinman-Newton": ("#009E73", "^", "-."),
        "SDA Doubling": ("#CC79A7", "D", ":"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.8), dpi=160)
    fig.suptitle("Continuous Algebraic Riccati Equation (CARE) Benchmark — Median ± IQR (5 Seeds)", fontsize=13, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for n in SIZES:
            vals = [r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar(SIZES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_xlabel("State Dimension $n$")
    ax.set_ylabel("Wall Time (ms, log)")
    ax.set_title("A. Wall-Time Scaling vs Dimension $n$ (Scale = 10)")
    ax.grid(True, alpha=0.25)

    ax = axes[0, 1]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for sc in SCALES:
            vals = [max(r["residual"], 1e-17) for r in records if r["sweep"] == "scale" and r["scale"] == sc and r["solver"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(min(l, med * 0.8)); hi.append(h)
        ax.errorbar(SCALES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Spectrum Spread Scale (log)")
    ax.set_ylabel("Backward-Error Residual (log)")
    ax.set_title("B. Normalized Riccati Residual vs Conditioning ($n = 24$)")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 0]
    for name, (c, m, ls) in styles.items():
        if name == "Hamiltonian Schur":
            continue
        ms, lo, hi = [], [], []
        for n in SIZES:
            sp = []
            for s in SEEDS:
                base = [r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["seed"] == s and r["solver"] == "Hamiltonian Schur"][0]
                cur = [r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["seed"] == s and r["solver"] == name][0]
                sp.append(base / cur)
            med, l, h = med_iqr(sp)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar(SIZES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3)
    ax.axhline(1.0, color="#333333", ls="--", lw=1.2)
    ax.set_xticks(SIZES)
    ax.set_xlabel("State Dimension $n$")
    ax.set_ylabel("Speedup Over Schur (×)")
    ax.set_title("C. Paired Speedup Relative to Hamiltonian Schur")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Hamiltonian Schur": (10, 12),
        "Matrix Sign": (10, -14),
        "Kleinman-Newton": (-10, 14),
        "SDA Doubling": (10, -16),
    }
    aligns = {"Hamiltonian Schur": "left", "Matrix Sign": "left", "Kleinman-Newton": "right", "SDA Doubling": "left"}
    for name, (c, m, _) in styles.items():
        rs = [r for r in records if r["sweep"] == "scale" and r["scale"] == 100.0 and r["solver"] == name]
        xs = [r["time_ms"] for r in rs]
        ys = [max(r["residual"], 1e-17) for r in rs]
        ax.scatter(xs, ys, color=c, marker=m, s=50, alpha=0.85)
        dx, dy = offsets[name]
        ax.annotate(name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points", ha=aligns[name], fontsize=8.5, fontweight="bold", color=c)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.25, y=0.28)
    ax.set_xlabel("Wall Time (ms, log)")
    ax.set_ylabel("Backward-Error Residual (log)")
    ax.set_title("D. Speed vs Residual Pareto ($n = 24$, Scale = 100)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
