import csv, gc, json, os, platform, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.quadrature import SOLVERS, make_problem

FAMILIES = ["Runge Peak", "Oscillatory", "Endpoint Sqrt"]
SEEDS = [11, 23, 37, 53, 71]
TOLS = [1e-4, 1e-7, 1e-10, 1e-12]
REPEATS = 7


def run_benchmark():
    records = []
    names = list(SOLVERS.keys())
    rng = np.random.default_rng(2026)

    for fam in FAMILIES:
        for seed in SEEDS:
            fn_int, a, b, exact = make_problem(fam, seed=seed)
            for tol in TOLS:
                order = list(names)
                rng.shuffle(order)
                for sname in order:
                    solver = SOLVERS[sname]
                    solver(fn_int, a, b, tol=tol)
                    times = []
                    val, ev = 0.0, 0
                    for _ in range(REPEATS):
                        gc.disable()
                        t0 = time.perf_counter()
                        val, ev = solver(fn_int, a, b, tol=tol)
                        t1 = time.perf_counter()
                        gc.enable()
                        times.append((t1 - t0) * 1000.0)
                    records.append({
                        "problem": fam, "seed": seed, "tol": tol, "solver": sname,
                        "time_ms": float(np.median(times)),
                        "time_iqr_ms": float(np.percentile(times, 75) - np.percentile(times, 25)),
                        "evals": int(ev), "abs_err": float(abs(val - exact)),
                    })

    os.makedirs("data", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    meta = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "matplotlib": matplotlib.__version__,
        "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
        "seeds": SEEDS,
        "tols": TOLS,
        "repeats": REPEATS,
        "problems": FAMILIES,
        "fejer2_nested_reuse": True,
    }
    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": meta, "records": records}, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P04 Quadrature V2 benchmark complete: {len(records)} records")


def med_iqr(vals):
    a = np.asarray(vals, dtype=float)
    q25, q50, q75 = np.percentile(a, [25, 50, 75])
    return q50, max(0.0, q50 - q25), max(0.0, q75 - q50)


def plot_results(records):
    styles = {
        "Adaptive Simpson": ("#D55E00", "o", "-"),
        "Romberg": ("#CC79A7", "s", "--"),
        "Gauss-Kronrod (G7/K15)": ("#0072B2", "^", "-."),
        "Fejer Type-II": ("#009E73", "D", ":"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.8), dpi=160)
    fig.suptitle("Numerical Quadrature Four-Engine Benchmark — Median ± IQR (5 Parameter Seeds)", fontsize=13, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for tol in TOLS:
            vals = [r["evals"] for r in records if r["problem"] == "Runge Peak" and r["tol"] == tol and r["solver"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(min(l, med * 0.8)); hi.append(h)
        ax.errorbar(TOLS, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("Target Tolerance ε (log, tighter →)")
    ax.set_ylabel("Function Evaluations (log)")
    ax.set_title("A. Evaluations vs Tolerance (Runge Peak Family)")
    ax.grid(True, alpha=0.25)

    ax = axes[0, 1]
    for name, (c, m, ls) in styles.items():
        xs, ys = [], []
        for tol in TOLS:
            rs = [r for r in records if r["problem"] == "Endpoint Sqrt" and r["tol"] == tol and r["solver"] == name]
            xs.append(float(np.median([r["evals"] for r in rs])))
            ys.append(max(float(np.median([r["abs_err"] for r in rs])), 1e-16))
        ax.plot(xs, ys, color=c, marker=m, ls=ls, lw=2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Median Function Evaluations (log)")
    ax.set_ylabel("Median Absolute Error (log)")
    ax.set_title("B. Algebraic Endpoint Singularity (√x·ln(1+x))")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 0]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for tol in TOLS:
            vals = [r["time_ms"] for r in records if r["problem"] == "Oscillatory" and r["tol"] == tol and r["solver"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(min(l, med * 0.8)); hi.append(h)
        ax.errorbar(TOLS, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("Target Tolerance ε (log, tighter →)")
    ax.set_ylabel("Wall Time (ms, log)")
    ax.set_title(r"C. Wall Time on Oscillatory Family ($e^{-0.5x}\cos \omega x$)")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Adaptive Simpson": (10, -16),
        "Romberg": (-10, 14),
        "Gauss-Kronrod (G7/K15)": (-12, -16),
        "Fejer Type-II": (14, 14),
    }
    aligns = {"Adaptive Simpson": "left", "Romberg": "right", "Gauss-Kronrod (G7/K15)": "right", "Fejer Type-II": "left"}
    for name, (c, m, _) in styles.items():
        rs = [r for r in records if r["tol"] == 1e-10 and r["solver"] == name]
        xs = [r["evals"] for r in rs]
        ys = [max(r["abs_err"], 1e-16) for r in rs]
        ax.scatter(xs, ys, color=c, marker=m, s=42, alpha=0.75)
        dx, dy = offsets[name]
        ax.annotate(
            name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points",
            ha=aligns[name], fontsize=8.5, fontweight="bold", color=c,
            arrowprops=dict(arrowstyle="-", color=c, alpha=0.55, lw=0.9),
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.28, y=0.30)
    ax.set_xlabel("Function Evaluations (log)")
    ax.set_ylabel("Absolute Error (log)")
    ax.set_title("D. Evals vs Achieved Error (ε = $10^{-10}$, All 3 Families)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
