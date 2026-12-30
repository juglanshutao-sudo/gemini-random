import json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from interpolators import natural_cubic_spline, pchip_interpolate, akima_interpolate, makima_interpolate

METHODS = {
    "NaturalCubic": natural_cubic_spline,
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
        is_monotone_target = sname in ("StepSigmoid", "PiecewiseRamp")
        sres = {}
        for mname, mfn in METHODS.items():
            mres = []
            for n in ns:
                xk = np.linspace(-1.0, 1.0, n)
                yk = fn(xk)
                _ = mfn(xk, yk, xq)  # warmup
                times = []
                for _ in range(15):
                    t0 = time.perf_counter()
                    yp = mfn(xk, yk, xq)
                    times.append((time.perf_counter() - t0) * 1000.0)
                rmse = float(np.sqrt(np.mean((yp - yq) ** 2)))
                max_err = float(np.max(np.abs(yp - yq)))
                overshoot = float(max(0.0, np.max(yp) - y_max, y_min - np.min(yp)))
                mono_viol = int(np.sum(np.diff(yp) < -1e-9)) if is_monotone_target else 0
                mres.append({
                    "n": n, "rmse": rmse, "max_err": max_err, "overshoot": overshoot,
                    "mono_violations": mono_viol,
                    "time_ms_median": float(np.median(times)),
                    "time_ms_iqr": float(np.percentile(times, 75) - np.percentile(times, 25)),
                })
            sres[mname] = mres
        results["scenarios"][sname] = sres

    os.makedirs("results", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    with open("results/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=140)
    colors = {"NaturalCubic": "#1f77b4", "PCHIP": "#d62728", "Akima": "#2ca02c", "Makima": "#9467bd"}
    markers = {"NaturalCubic": "o", "PCHIP": "s", "Akima": "^", "Makima": "D"}
    styles = {"NaturalCubic": "-", "PCHIP": "--", "Akima": "-.", "Makima": ":"}

    ax = axes[0]
    for mname in METHODS:
        ys = [r["rmse"] for r in results["scenarios"]["SmoothSinExp"][mname]]
        ax.loglog(ns, ys, marker=markers[mname], color=colors[mname], linewidth=2, label=mname)
    ax.set_xticks(ns)
    ax.set_xticklabels([str(n) for n in ns])
    ax.minorticks_off()
    ax.set_title("A. Smooth Convergence (SinExp)")
    ax.set_xlabel("Knots n")
    ax.set_ylabel("RMSE (log)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=8.5, framealpha=0.9)

    ax = axes[1]
    xk = np.linspace(-1.0, 1.0, 21)
    yk = scenarios["PiecewiseRamp"](xk)
    ax.plot(xq, scenarios["PiecewiseRamp"](xq), "k-", linewidth=1.2, alpha=0.5, label="Ground Truth")
    for mname, mfn in METHODS.items():
        yp = mfn(xk, yk, xq)
        ax.plot(xq, yp, color=colors[mname], linestyle=styles[mname], linewidth=2.0, label=mname)
    ax.set_xlim(0.05, 0.55)
    ax.set_ylim(0.65, 1.06)
    ax.set_title("B. Ramp Knee Overshoot Zoom (n=21)")
    ax.set_xlabel("x (zoom near upper knee)")
    ax.set_ylabel("y(x)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", fontsize=8.5, framealpha=0.9)

    ax = axes[2]
    mnames = list(METHODS.keys())
    xidx = np.arange(len(mnames))
    ov_step11 = [results["scenarios"]["StepSigmoid"][m][0]["overshoot"] for m in mnames]
    ov_ramp21 = [results["scenarios"]["PiecewiseRamp"][m][1]["overshoot"] for m in mnames]
    w = 0.36
    b1 = ax.bar(xidx - w / 2, ov_step11, w, label="StepSigmoid (n=11)", color="#4c78a8")
    b2 = ax.bar(xidx + w / 2, ov_ramp21, w, label="PiecewiseRamp (n=21)", color="#f58518")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        lbl = "0" if h < 1e-12 else f"{h:.3f}"
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.0015, lbl, ha="center", va="bottom", fontsize=8)
    ax.set_xticks(xidx)
    ax.set_xticklabels(mnames, fontsize=8.5)
    ax.set_title("C. Max Overshoot Amplitude")
    ax.set_ylabel("Max Excursion Beyond [ymin, ymax]")
    ax.set_ylim(0, max(ov_step11 + ov_ramp21) * 1.25 + 0.005)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.9)

    fig.suptitle("Monotone & Shape-Preserving 1D Interpolation Benchmark (V2, O(n) Thomas Spline)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("assets/benchmark.png", dpi=140)
    plt.close(fig)
    print("P01 V2 benchmark done.")

if __name__ == "__main__":
    run_benchmark()
