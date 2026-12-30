import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from solvers import newton_raphson, broyden_good, levenberg_marquardt, anderson_acceleration

def make_bratu(n=20, lam=2.0):
    h = 1.0 / (n + 1)
    def F(u):
        res = np.zeros(n)
        for i in range(n):
            ul = u[i - 1] if i > 0 else 0.0
            ur = u[i + 1] if i < n - 1 else 0.0
            res[i] = (ul - 2.0 * u[i] + ur) / (h * h) + lam * np.exp(u[i])
        return res
    def J(u):
        M = np.zeros((n, n))
        for i in range(n):
            M[i, i] = -2.0 / (h * h) + lam * np.exp(u[i])
            if i > 0: M[i, i - 1] = 1.0 / (h * h)
            if i < n - 1: M[i, i + 1] = 1.0 / (h * h)
        return M
    return F, J, np.zeros(n)

def make_rosenbrock_grad():
    def F(x):
        return np.array([-400.0 * x[0] * (x[1] - x[0] ** 2) - 2.0 * (1.0 - x[0]), 200.0 * (x[1] - x[0] ** 2)])
    def J(x):
        return np.array([[1200.0 * x[0] ** 2 - 400.0 * x[1] + 2.0, -400.0 * x[0]], [-400.0 * x[0], 200.0]])
    return F, J, np.array([-1.2, 1.0])

def make_trigonometric(n=10):
    def F(x):
        s = np.sum(np.cos(x))
        idx = np.arange(1, n + 1, dtype=float)
        return n - s + idx * (1.0 - np.cos(x)) - np.sin(x)
    return F, None, np.full(n, 0.5 / n)

def run_benchmark():
    problems = {
        "RosenbrockGrad(2D)": (make_rosenbrock_grad(), 1e-3),
        "BratuBVP(20D)": (make_bratu(20, 2.0), 1e-3),
        "Trigonometric(10D)": (make_trigonometric(10), 0.15),
    }
    results = {}
    for pname, ((F, J, x0), beta) in problems.items():
        pres = {}
        solvers = {
            "Newton": lambda: newton_raphson(F, x0, J_fn=J),
            "Broyden": lambda: broyden_good(F, x0, J_fn=J),
            "LevenbergMarquardt": lambda: levenberg_marquardt(F, x0, J_fn=J),
            "Anderson": lambda: anderson_acceleration(F, x0, m=5, beta=beta),
        }
        for sname, sfn in solvers.items():
            _ = sfn()
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                x, hist, fevs = sfn()
                ts.append((time.perf_counter() - t0) * 1000.0)
            pres[sname] = {
                "iters": len(hist) - 1,
                "fevs": int(fevs),
                "final_res": float(hist[-1]),
                "time_ms_median": float(np.median(ts)),
                "history": [float(v) for v in hist[:60]],
            }
        results[pname] = pres

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(14.2, 4.4), dpi=140)
    colors = {"Newton": "#1f77b4", "Broyden": "#ff7f0e", "LevenbergMarquardt": "#2ca02c", "Anderson": "#d62728"}
    for ax, pname in zip(axes[:2], ["BratuBVP(20D)", "Trigonometric(10D)"]):
        for sname, col in colors.items():
            h = results[pname][sname]["history"]
            ax.semilogy(range(len(h)), np.maximum(h, 1e-16), linewidth=2, color=col, label=sname)
        ax.set_title(f"Convergence: {pname}")
        ax.set_xlabel("Iteration")
        ax.set_ylabel("||F(x)||_2 (log)")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8)

    ax = axes[2]
    pnames = list(problems.keys())
    x = np.arange(len(pnames))
    w = 0.2
    for idx, (sname, col) in enumerate(colors.items()):
        vals = [results[p][sname]["time_ms_median"] for p in pnames]
        ax.bar(x + (idx - 1.5) * w, vals, w, color=col, label=sname)
    ax.set_yscale("log")
    ax.set_xticks(x); ax.set_xticklabels(["Rosen2D", "Bratu20D", "Trig10D"], fontsize=8.5)
    ax.set_ylabel("Median Runtime ms (log)")
    ax.set_title("Runtime Comparison")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=7.5)

    fig.suptitle("Nonlinear System Solvers Benchmark (Newton vs Broyden vs LM vs Anderson)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P01 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
