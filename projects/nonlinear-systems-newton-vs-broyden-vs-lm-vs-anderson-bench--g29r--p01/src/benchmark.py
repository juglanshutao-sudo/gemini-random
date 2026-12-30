import json, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from solvers import newton_raphson, broyden_good, levenberg_marquardt, anderson_acceleration


def make_bratu(n=20, lam=1.0):
    h = 1.0 / (n + 1)
    h2 = h * h
    A = np.zeros((n, n))
    for i in range(n):
        A[i, i] = -2.0 / h2
        if i > 0:
            A[i, i - 1] = 1.0 / h2
        if i < n - 1:
            A[i, i + 1] = 1.0 / h2
    A_inv = np.linalg.inv(A)

    def F(u):
        return A @ u + lam * np.exp(u)

    def J(u):
        return A + np.diag(lam * np.exp(u))

    def precond(r):
        return A_inv @ r

    return F, J, precond, np.zeros(n)


def make_rosenbrock_grad():
    def F(x):
        return np.array([-2.0 * (1.0 - x[0]) - 400.0 * x[0] * (x[1] - x[0] ** 2), 200.0 * (x[1] - x[0] ** 2)])

    def J(x):
        return np.array([[2.0 - 400.0 * x[1] + 1200.0 * x[0] ** 2, -400.0 * x[0]], [-400.0 * x[0], 200.0]])

    x0 = np.array([-1.2, 1.0])
    J0_inv = np.linalg.inv(J(x0))
    return F, J, (lambda r: J0_inv @ r), x0


def make_trig(n=10):
    idx = np.arange(1, n + 1, dtype=float)

    def F(x):
        s = np.sum(np.cos(x))
        return n - s + idx * (1.0 - np.cos(x)) - np.sin(x)

    return F, None, None, np.full(n, 1.0 / n)


def time_solver(fn, warmup=3, reps=25):
    for _ in range(warmup):
        fn()
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    arr = np.array(ts)
    return float(np.median(arr)), float(np.percentile(arr, 25)), float(np.percentile(arr, 75))


def run_benchmark():
    problems = [
        ("RosenbrockGrad(2D)", *make_rosenbrock_grad(), 0.25),
        ("BratuBVP(20D)", *make_bratu(20, 1.0), 1.0),
        ("Trigonometric(10D)", *make_trig(10), 0.15),
    ]
    results = {}
    for pname, F, J, precond, x0, beta_aa in problems:
        solvers = {
            "Newton (FD/Exact)": lambda F=F, x0=x0, J=J: newton_raphson(F, x0, J_fn=J, tol=1e-10, max_iter=100),
            "Broyden": lambda F=F, x0=x0, J=J: broyden_good(F, x0, J_fn=J, tol=1e-10, max_iter=150),
            "Levenberg-Marquardt": lambda F=F, x0=x0, J=J: levenberg_marquardt(F, x0, J_fn=J, tol=1e-10, max_iter=150),
            "Anderson (Precond)" if precond is not None else "Anderson (Raw)": (
                lambda F=F, x0=x0, b=beta_aa, p=precond: anderson_acceleration(F, x0, m=5, beta=b, tol=1e-10, max_iter=200, precond=p)
            ),
        }
        # Also run fair Matrix-Free (J_fn=None) Newton on BratuBVP for apples-to-apples disclosure
        if pname == "BratuBVP(20D)":
            solvers["Newton (Matrix-Free FD)"] = lambda F=F, x0=x0: newton_raphson(F, x0, J_fn=None, tol=1e-10, max_iter=100)
        results[pname] = {}
        for sname, sfn in solvers.items():
            x, hist, meta = sfn()
            med, q25, q75 = time_solver(sfn)
            results[pname][sname] = {
                "iters": len(hist) - 1,
                "fevs": int(meta["fevs"]),
                "jevs": int(meta["jevs"]),
                "converged": bool(meta["converged"]),
                "stop_reason": meta["stop_reason"],
                "final_res": float(hist[-1]),
                "time_ms_median": round(med, 4),
                "time_ms_q25": round(q25, 4),
                "time_ms_q75": round(q75, 4),
                "history": [float(v) for v in hist[:80]],
            }
    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # 3-panel figure with zero legend overlap, mathtext labels, and IQR error bars
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.8), dpi=150)
    palette = {
        "Newton (FD/Exact)": "#1f77b4",
        "Broyden": "#ff7f0e",
        "Levenberg-Marquardt": "#2ca02c",
        "Anderson": "#d62728",
    }
    labels_short = ["Newton", "Broyden", "LM", "Anderson"]

    for ax, (title_prefix, pname) in zip(axes[:2], [("A. ", "BratuBVP(20D)"), ("B. ", "RosenbrockGrad(2D)")]):
        for lbl, key_prefix in zip(labels_short, ["Newton (FD/Exact)", "Broyden", "Levenberg-Marquardt", "Anderson"]):
            mkey = next(k for k in results[pname] if k.startswith(key_prefix))
            h = np.maximum(results[pname][mkey]["history"], 1e-16)
            ax.semilogy(range(len(h)), h, label=lbl, color=palette[key_prefix], linewidth=2.0)
        ax.axhline(1e-10, color="#666666", linestyle=":", linewidth=1.1, label=r"tol ($10^{-10}$)")
        ax.set_title(f"{title_prefix}Convergence: {pname}", fontsize=11, fontweight="bold")
        ax.set_xlabel("Iteration")
        ax.set_ylabel(r"$\|F(x)\|_2$ (log scale)")
        ax.grid(True, alpha=0.3)

    ax3 = axes[2]
    pnames = list(results.keys())
    x_pos = np.arange(len(pnames))
    w = 0.19
    for idx, (lbl, key_prefix) in enumerate(zip(labels_short, ["Newton (FD/Exact)", "Broyden", "Levenberg-Marquardt", "Anderson"])):
        meds, err_lo, err_hi, convs = [], [], [], []
        for p in pnames:
            mkey = next(k for k in results[p] if k.startswith(key_prefix))
            r = results[p][mkey]
            meds.append(r["time_ms_median"])
            err_lo.append(max(0.0, r["time_ms_median"] - r["time_ms_q25"]))
            err_hi.append(max(0.0, r["time_ms_q75"] - r["time_ms_median"]))
            convs.append(r["converged"])
        bars = ax3.bar(
            x_pos + (idx - 1.5) * w,
            meds,
            w,
            yerr=[err_lo, err_hi],
            capsize=2.5,
            label=lbl,
            color=palette[key_prefix],
            error_kw={"elinewidth": 1.0, "ecolor": "#222222"},
        )
        for b, ok in zip(bars, convs):
            if not ok:
                b.set_hatch("//")
                b.set_edgecolor("#111111")
                ax3.text(b.get_x() + b.get_width() / 2, b.get_height() * 1.25, "x", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax3.set_yscale("log")
    ax3.set_ylim(0.05, 40.0)
    ax3.set_yticks([0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0])
    ax3.set_yticklabels(["0.2", "0.5", "1", "2", "5", "10", "20"])
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels(["Rosen2D", "Bratu20D", "Trig10D"])
    ax3.set_ylabel("Median Runtime (ms, IQR, log)")
    ax3.set_title("C. Runtime Comparison (25 reps)", fontsize=11, fontweight="bold")
    ax3.grid(True, axis="y", alpha=0.3)

    handles, leg_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", bbox_to_anchor=(0.5, 0.94), ncol=5, frameon=True, fontsize=9.5)
    fig.suptitle("Nonlinear System Solvers Benchmark (Newton vs Broyden vs LM vs Precond Anderson)", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P01 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
