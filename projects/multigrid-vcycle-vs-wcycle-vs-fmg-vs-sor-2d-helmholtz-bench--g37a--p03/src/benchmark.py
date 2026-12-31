import csv, gc, json, os, platform, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter
from src.multigrid import SOLVERS, make_helmholtz_2d

SEEDS = [11, 23, 37, 53, 71]
SIZES = [17, 33, 65, 129]
REPEATS = 5


def run_benchmark():
    records = []
    names = list(SOLVERS.keys())
    rng = np.random.default_rng(2026)

    for n in SIZES:
        for seed in SEEDS:
            f, u_ex, h, sigma = make_helmholtz_2d(n, sigma=4.0, seed=seed)
            order = list(names)
            rng.shuffle(order)
            for name in order:
                fn = SOLVERS[name]
                fn(f, h, sigma)
                times = []
                u, iters, rel = None, 0, 0.0
                for _ in range(REPEATS):
                    gc.disable()
                    t0 = time.perf_counter()
                    u, iters, rel = fn(f, h, sigma)
                    t1 = time.perf_counter()
                    gc.enable()
                    times.append((t1 - t0) * 1000.0)
                l2_err = float(np.linalg.norm(u - u_ex) / np.linalg.norm(u_ex))
                records.append({
                    "n": n, "unknowns": (n - 2) ** 2, "seed": seed, "solver": name,
                    "time_ms": float(np.median(times)), "time_iqr_ms": float(np.percentile(times, 75) - np.percentile(times, 25)),
                    "iters": int(iters), "rel_residual": rel, "l2_err": l2_err,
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
        "sizes": SIZES,
        "repeats": REPEATS,
        "sigma": 4.0,
        "tol": 1e-8,
        "residual_check_cadence": "every_cycle_or_iteration",
    }
    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": meta, "records": records}, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P03 Multigrid V2 benchmark complete: {len(records)} records")


def med_iqr(vals):
    a = np.asarray(vals, dtype=float)
    q25, q50, q75 = np.percentile(a, [25, 50, 75])
    return q50, max(0.0, q50 - q25), max(0.0, q75 - q50)


def plot_results(records):
    styles = {
        "MG V-Cycle": ("#0072B2", "o", "-"),
        "MG W-Cycle": ("#CC79A7", "D", ":"),
        "Full Multigrid (FMG)": ("#009E73", "^", "-."),
        "Optimal RB-SOR": ("#D55E00", "s", "--"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.8), dpi=160)
    fig.suptitle("2D Modified Helmholtz Geometric Multigrid Benchmark — Median ± IQR (5 Seeds)", fontsize=13, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for n in SIZES:
            vals = [r["time_ms"] for r in records if r["n"] == n and r["solver"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar(SIZES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3, label=name)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_xticklabels([f"{n}×{n}" for n in SIZES])
    ax.set_xlabel("Grid Resolution N × N")
    ax.set_ylabel("Wall Time to $10^{-8}$ (ms, log)")
    ax.set_title("A. Solve Time Scaling ($O(N^2)$ MG vs $O(N^3)$ SOR)")
    ax.grid(True, alpha=0.25)

    ax = axes[0, 1]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for n in SIZES:
            vals = [r["iters"] for r in records if r["n"] == n and r["solver"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar(SIZES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_xticklabels([f"{n}×{n}" for n in SIZES])
    ax.set_xlabel("Grid Resolution N × N")
    ax.set_ylabel("Cycles / Iterations (log)")
    ax.set_title("B. Grid-Independent MG Cycles vs Growing SOR Iters")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 0]
    for name, (c, m, ls) in styles.items():
        if name == "Optimal RB-SOR":
            continue
        ms, lo, hi = [], [], []
        for n in SIZES:
            sp = []
            for s in SEEDS:
                base = [r["time_ms"] for r in records if r["n"] == n and r["seed"] == s and r["solver"] == "Optimal RB-SOR"][0]
                cur = [r["time_ms"] for r in records if r["n"] == n and r["seed"] == s and r["solver"] == name][0]
                sp.append(base / cur)
            med, l, h = med_iqr(sp)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar(SIZES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3)
    ax.axhline(1.0, color="#333333", ls="--", lw=1.2)
    ax.set_xscale("log", base=2)
    ax.set_xticks(SIZES)
    ax.set_xticklabels([f"{n}×{n}" for n in SIZES])
    ax.set_xlabel("Grid Resolution N × N")
    ax.set_ylabel("Speedup Over RB-SOR (×)")
    ax.set_title("C. Paired Speedup Over Optimal RB-SOR")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "MG V-Cycle": (10, -14),
        "MG W-Cycle": (10, 10),
        "Full Multigrid (FMG)": (10, 12),
        "Optimal RB-SOR": (-10, 12),
    }
    aligns = {"MG V-Cycle": "left", "MG W-Cycle": "left", "Full Multigrid (FMG)": "left", "Optimal RB-SOR": "right"}
    for name, (c, m, _) in styles.items():
        rs = [r for r in records if r["n"] == 129 and r["solver"] == name]
        xs = [r["time_ms"] for r in rs]
        ys = [max(r["rel_residual"], 1e-12) for r in rs]
        ax.scatter(xs, ys, color=c, marker=m, s=50, alpha=0.85)
        dx, dy = offsets[name]
        ax.annotate(name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points", ha=aligns[name], fontsize=8.5, fontweight="bold", color=c)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.24, y=0.28)
    ax.xaxis.set_major_locator(FixedLocator([20, 40, 80, 160, 320]))
    ax.xaxis.set_major_formatter(FixedFormatter(["20", "40", "80", "160", "320"]))
    ax.set_xlabel("Wall Time (ms, log)")
    ax.set_ylabel("Final Relative Residual (log)")
    ax.set_title("D. Speed vs Residual Pareto (129 × 129 Grid)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
