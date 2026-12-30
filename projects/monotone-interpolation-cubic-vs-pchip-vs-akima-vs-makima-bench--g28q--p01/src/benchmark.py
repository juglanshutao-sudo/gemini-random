import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from interpolators import natural_cubic_spline, pchip_interpolate, akima_interpolate, makima_interpolate

METHODS = {
    "CubicSpline": natural_cubic_spline,
    "PCHIP": pchip_interpolate,
    "Akima": akima_interpolate,
    "Makima": makima_interpolate,
}

def run_benchmark():
    scenarios = {
        "SmoothSinExp": lambda x: np.sin(2.5 * x) * np.exp(-0.2 * x),
        "Runge": lambda x: 1.0 / (1.0 + 25.0 * x * x),
        "StepSigmoid": lambda x: 1.0 / (1.0 + np.exp(-18.0 * x)),
        "PiecewiseRamp": lambda x: np.where(x < -0.2, 0.0, np.where(x > 0.2, 1.0, (x + 0.2) / 0.4)),
    }
    ns = [11, 21, 41, 81]
    xq = np.linspace(-1.0, 1.0, 1001)
    results = {"scenarios": {}}
    for sname, fn in scenarios.items():
        yq = fn(xq)
        y_min, y_max = float(np.min(yq)), float(np.max(yq))
        sres = {}
        for mname, mfn in METHODS.items():
            mres = []
            for n in ns:
                xk = np.linspace(-1.0, 1.0, n)
                yk = fn(xk)
                _ = mfn(xk, yk, xq)  # warmup
                times = []
                for _ in range(5):
                    t0 = time.perf_counter()
                    yp = mfn(xk, yk, xq)
                    times.append((time.perf_counter() - t0) * 1000.0)
                rmse = float(np.sqrt(np.mean((yp - yq) ** 2)))
                max_err = float(np.max(np.abs(yp - yq)))
                overshoot = float(max(0.0, np.max(yp) - y_max, y_min - np.min(yp)))
                mres.append({"n": n, "rmse": rmse, "max_err": max_err, "overshoot": overshoot, "time_ms": float(np.median(times))})
            sres[mname] = mres
        results["scenarios"][sname] = sres

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=140)
    colors = {"CubicSpline": "#1f77b4", "PCHIP": "#d62728", "Akima": "#2ca02c", "Makima": "#9467bd"}
    markers = {"CubicSpline": "o", "PCHIP": "s", "Akima": "^", "Makima": "D"}

    # Panel A: Convergence on SmoothSinExp
    ax = axes[0]
    for mname in METHODS:
        ys = [r["rmse"] for r in results["scenarios"]["SmoothSinExp"][mname]]
        ax.loglog(ns, ys, marker=markers[mname], color=colors[mname], linewidth=2, label=mname)
    ax.set_title("A. Smooth Convergence (SinExp)")
    ax.set_xlabel("Knots n")
    ax.set_ylabel("RMSE (log)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=8.5, framealpha=0.9)

    # Panel B: Overshoot on PiecewiseRamp (n=21)
    ax = axes[1]
    xk = np.linspace(-1.0, 1.0, 21)
    yk = scenarios["PiecewiseRamp"](xk)
    ax.plot(xq, scenarios["PiecewiseRamp"](xq), "k--", linewidth=1.2, alpha=0.7, label="Ground Truth")
    for mname, mfn in METHODS.items():
        yp = mfn(xk, yk, xq)
        ax.plot(xq, yp, color=colors[mname], linewidth=1.8, label=mname)
    ax.set_title("B. Ramp Overshoot Profile (n=21)")
    ax.set_xlabel("x")
    ax.set_ylabel("y(x)")
    ax.set_ylim(-0.18, 1.18)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.9)

    # Panel C: Max Overshoot Summary across StepSigmoid & PiecewiseRamp (n=21)
    ax = axes[2]
    mnames = list(METHODS.keys())
    xidx = np.arange(len(mnames))
    ov_step = [results["scenarios"]["StepSigmoid"][m][1]["overshoot"] for m in mnames]
    ov_ramp = [results["scenarios"]["PiecewiseRamp"][m][1]["overshoot"] for m in mnames]
    w = 0.36
    b1 = ax.bar(xidx - w / 2, ov_step, w, label="StepSigmoid (n=21)", color="#4c78a8")
    b2 = ax.bar(xidx + w / 2, ov_ramp, w, label="PiecewiseRamp (n=21)", color="#f58518")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.002, f"{h:.4f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(xidx)
    ax.set_xticklabels(mnames, fontsize=9)
    ax.set_title("C. Max Overshoot Amplitude")
    ax.set_ylabel("Overshoot |y_pred - [ymin, ymax]|")
    ax.set_ylim(0, max(ov_step + ov_ramp) * 1.25 + 0.01)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.9)

    fig.suptitle("Monotone & Shape-Preserving 1D Interpolation Benchmark (V1)", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P01 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
