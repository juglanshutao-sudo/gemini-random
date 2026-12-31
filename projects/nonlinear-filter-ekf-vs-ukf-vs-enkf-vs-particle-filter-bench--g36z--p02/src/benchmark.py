import csv, gc, json, os, platform, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.filters import FILTERS, DT, simulate_trajectory

SEEDS = [101, 202, 303, 404, 505, 606]
NOISE_LEVELS = [("Low", 0.05, 0.15, 0.02), ("Medium", 0.12, 0.45, 0.05), ("High", 0.25, 1.00, 0.12)]
STEPS = 80
REPEATS = 3

def run():
    base = Path(__file__).resolve().parent.parent
    (base / "data").mkdir(exist_ok=True)
    (base / "assets").mkdir(exist_ok=True)
    records = []
    time_series_med = {}
    order_rng = np.random.default_rng(20263602)

    for reg_idx, (label, q_std, r_rng, r_brg) in enumerate(NOISE_LEVELS):
        err_curves = {name: [] for name in FILTERS}
        for seed in SEEDS:
            rng = np.random.default_rng(seed + reg_idx * 1000)
            xs, ys, Q, R = simulate_trajectory(STEPS, q_std, r_rng, r_brg, rng)
            x0 = np.array([12.5, -4.5, 1.2, 0.8], dtype=np.float64)
            P0 = np.diag([2.0, 2.0, 0.5, 0.5])
            order = list(FILTERS.keys())
            order_rng.shuffle(order)
            for name in order:
                FILTERS[name](ys, Q, R, x0, P0, np.random.default_rng(1))  # full-length warmup
                times = []
                est = covs = None
                gc.collect(); gc.disable()
                try:
                    for rep in range(REPEATS):
                        frng = np.random.default_rng(seed * 31 + reg_idx * 97 + rep)
                        t0 = time.perf_counter()
                        est, covs = FILTERS[name](ys, Q, R, x0, P0, frng)
                        t1 = time.perf_counter()
                        times.append((t1 - t0) * 1000.0)
                finally:
                    gc.enable()
                pos_err = np.hypot(est[:, 0] - xs[:, 0], est[:, 1] - xs[:, 1])
                rmse = float(np.sqrt(np.mean(pos_err**2)))
                nees_vals = [float((xs[k] - est[k]) @ np.linalg.solve(covs[k] + 1e-8 * np.eye(4), xs[k] - est[k])) for k in range(STEPS)]
                nees = float(np.mean(nees_vals))
                records.append({"noise": label, "seed": seed, "filter": name, "pos_rmse": rmse, "nees": nees, "time_ms": round(float(np.median(times)), 4)})
                if label == "High":
                    err_curves[name].append(pos_err)
        if label == "High":
            for name, arrs in err_curves.items():
                A = np.vstack(arrs)
                time_series_med[name] = {
                    "med": np.median(A, axis=0).tolist(),
                    "q25": np.percentile(A, 25, axis=0).tolist(),
                    "q75": np.percentile(A, 75, axis=0).tolist(),
                }

    payload = {
        "metadata": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "matplotlib": matplotlib.__version__,
            "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
            "dt": DT,
            "steps": STEPS,
            "repeats": REPEATS,
            "seeds": SEEDS,
            "noise_levels": NOISE_LEVELS,
            "ukf_params": {"alpha": 1.0, "beta": 2.0, "kappa": 1.0},
            "enkf_m": 80,
            "pf_particles": 400,
        },
        "records": records,
    }
    (base / "data" / "benchmark_results.json").write_text(json.dumps(payload, indent=2))
    with (base / "data" / "benchmark_raw.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["noise", "seed", "filter", "pos_rmse", "nees", "time_ms"])
        w.writeheader(); w.writerows(records)
    plot(records, time_series_med, base / "assets" / "benchmark.png")

def plot(records, ts_med, out_path):
    styles = {
        "EKF": ("#D55E00", "o", "-"),
        "UKF": ("#0072B2", "^", "--"),
        "EnKF (M=80)": ("#009E73", "s", "-."),
        "SIR Particle (N=400)": ("#CC79A7", "D", ":"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=180)
    fig.suptitle("Nonlinear Range-Bearing State Estimation Benchmark — Median ± IQR (6 Seeds)", fontsize=14, fontweight="bold", y=0.97)

    ax = axes[0, 0]
    t = np.arange(STEPS)
    for name, (c, mk, ls) in styles.items():
        m = np.array(ts_med[name]["med"])
        q25 = np.array(ts_med[name]["q25"]); q75 = np.array(ts_med[name]["q75"])
        ax.plot(t, m, color=c, marker=mk, linestyle=ls, markevery=10, linewidth=2, label=name)
        ax.fill_between(t, q25, q75, color=c, alpha=0.10)
    ax.set_title("A. Position Error Trajectory Over Time (High Noise)")
    ax.set_xlabel("Time Step $k$"); ax.set_ylabel("Position Error (m)")
    ax.grid(True, alpha=0.25)

    ax = axes[0, 1]
    labels = [x[0] for x in NOISE_LEVELS]
    x = np.arange(len(labels)); width = 0.19
    for idx, (name, (c, _, _)) in enumerate(styles.items()):
        ys, lo, hi = [], [], []
        for nl in labels:
            vs = [r["pos_rmse"] for r in records if r["noise"] == nl and r["filter"] == name]
            m = float(np.median(vs)); q1, q3 = np.percentile(vs, [25, 75])
            ys.append(m); lo.append(max(0.0, m - q1)); hi.append(max(0.0, q3 - m))
        ax.bar(x + (idx - 1.5) * width, ys, width, yerr=[lo, hi], color=c, capsize=3, alpha=0.9)
    ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.set_title("B. Position RMSE Across Noise Regimes")
    ax.set_xlabel("Noise Regime"); ax.set_ylabel("Position RMSE (m)")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[1, 0]
    for idx, (name, (c, mk, _)) in enumerate(styles.items()):
        ys, lo, hi = [], [], []
        for nl in labels:
            vs = [r["nees"] for r in records if r["noise"] == nl and r["filter"] == name]
            m = float(np.median(vs)); q1, q3 = np.percentile(vs, [25, 75])
            ys.append(m); lo.append(max(0.0, m - q1)); hi.append(max(0.0, q3 - m))
        ax.errorbar(x + (idx - 1.5) * 0.16, ys, yerr=[lo, hi], fmt=mk, color=c, markersize=7, capsize=4, linewidth=1.8)
    ax.axhline(4.0, color="#222222", linestyle="--", linewidth=1.3)
    ax.text(2.42, 4.18, "Ideal NEES = 4.0 ($d=4$)", fontsize=8.5, color="#222222", ha="right", va="bottom", bbox=dict(facecolor="white", alpha=0.85, edgecolor="none", pad=1.5))
    ax.set_xticks(x); ax.set_xticklabels(labels); ax.set_xlim(-0.5, 2.5)
    ax.set_title("C. Filter Consistency (Mean NEES Point-Range, Ideal = 4.0)")
    ax.set_xlabel("Noise Regime"); ax.set_ylabel("Mean NEES")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[1, 1]
    offsets = {"EKF": (8, 8), "UKF": (8, -14), "EnKF (M=80)": (8, 8), "SIR Particle (N=400)": (-10, -16)}
    aligns = {"EKF": "left", "UKF": "left", "EnKF (M=80)": "left", "SIR Particle (N=400)": "right"}
    for name, (c, mk, _) in styles.items():
        sub = [r for r in records if r["noise"] == "High" and r["filter"] == name]
        xs = [r["time_ms"] for r in sub]; ys = [r["pos_rmse"] for r in sub]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        dx, dy = offsets[name]
        ax.annotate(name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points", ha=aligns[name], fontsize=8.5, fontweight="bold", color=c)
    ax.set_xscale("log"); ax.margins(x=0.18, y=0.16)
    ax.set_title("D. Runtime vs Accuracy Pareto (High Noise, 80 Steps)")
    ax.set_xlabel("Wall Time (ms, log)"); ax.set_ylabel("Position RMSE (m)")
    ax.grid(True, alpha=0.25)

    handles, labels_l = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels_l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.93), frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)

if __name__ == "__main__":
    run()
