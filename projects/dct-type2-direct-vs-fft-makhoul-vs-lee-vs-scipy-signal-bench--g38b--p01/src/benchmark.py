import csv, gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.dct_engines import SOLVERS, make_piecewise_signal, idct2_ortho, compaction_psnr

COLORS = {
    "Direct O(N²) Matrix": "#D55E00",
    "Makhoul N-FFT": "#0072B2",
    "Lee (1984) Radix-2": "#CC79A7",
    "SciPy PocketFFT": "#009E73",
}
MARKERS = {
    "Direct O(N²) Matrix": "o",
    "Makhoul N-FFT": "s",
    "Lee (1984) Radix-2": "^",
    "SciPy PocketFFT": "D",
}
LINES = {
    "Direct O(N²) Matrix": "-",
    "Makhoul N-FFT": "--",
    "Lee (1984) Radix-2": ":",
    "SciPy PocketFFT": "-.",
}


def time_fn(fn, x, repeats=15):
    fn(x)
    times = []
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            out = fn(x)
            times.append((time.perf_counter() - t0) * 1e3)
    finally:
        gc.enable()
    q25, q50, q75 = np.percentile(times, [25, 50, 75])
    return out, float(q50), float(q75 - q25)


def asym_q(vals):
    q25, q50, q75 = np.percentile(vals, [25, 50, 75])
    return float(q50), max(float(q50 - q25), 0.0), max(float(q75 - q50), 0.0)


def run_benchmark():
    seeds = [11, 22, 33, 44, 55]
    sizes = [64, 128, 256, 512, 1024]
    records = []

    for n in sizes:
        for seed in seeds:
            x = make_piecewise_signal(n, seed)
            for name, fn in SOLVERS.items():
                c, t_med, t_iqr = time_fn(fn, x, repeats=11 if n <= 512 else 7)
                rt_err = float(np.linalg.norm(idct2_ortho(c) - x) / max(np.linalg.norm(x), 1e-15))
                psnr10 = compaction_psnr(x, c, 0.10)
                records.append({
                    "n": n, "seed": seed, "solver": name,
                    "time_ms": t_med, "time_iqr_ms": t_iqr,
                    "roundtrip_err": max(rt_err, 1e-17),
                    "psnr_10pct_db": psnr10,
                })

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(exist_ok=True)
    (root / "assets").mkdir(exist_ok=True)
    with open(root / "data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": {"seeds": seeds, "sizes": sizes, "uncached": True, "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset")}, "records": records}, f, indent=2)
    with open(root / "data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_benchmark(records, sizes, root / "assets/benchmark.png")
    print(f"P01 DCT-II V2 benchmark complete: {len(records)} records")


def plot_benchmark(records, sizes, out_path):
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), dpi=160)
    axA, axB, axC, axD = axes.flat
    names = list(SOLVERS.keys())

    for name in names:
        ys, lo, hi = [], [], []
        for n in sizes:
            m, dl, dh = asym_q([r["time_ms"] for r in records if r["n"] == n and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axA.errorbar(sizes, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axA.set_xscale("log", base=2); axA.set_yscale("log")
    axA.set_xticks(sizes); axA.set_xticklabels([str(s) for s in sizes])
    axA.set_title("A. Uncached DCT-II Latency Scaling (Log-Log)")
    axA.set_xlabel("Signal Length N"); axA.set_ylabel("Wall Time (ms, log)")

    for name in names[1:]:
        ys, lo, hi = [], [], []
        for n in sizes:
            ratios = []
            for seed in sorted({r["seed"] for r in records}):
                t_dir = next(r["time_ms"] for r in records if r["n"] == n and r["seed"] == seed and r["solver"] == "Direct O(N²) Matrix")
                t_cur = next(r["time_ms"] for r in records if r["n"] == n and r["seed"] == seed and r["solver"] == name)
                ratios.append(t_dir / t_cur)
            m, dl, dh = asym_q(ratios)
            ys.append(m); lo.append(dl); hi.append(dh)
        axB.errorbar(sizes, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axB.axhline(1.0, color="#444", linestyle="--", linewidth=1, label="Direct O(N²) Baseline (1×)")
    axB.set_xscale("log", base=2); axB.set_yscale("log")
    axB.set_xticks(sizes); axB.set_xticklabels([str(s) for s in sizes])
    axB.set_title("B. Paired Speedup Over Direct O(N²) Matrix")
    axB.set_xlabel("Signal Length N"); axB.set_ylabel("Speedup Factor (×, log)")

    for name in names:
        ys, lo, hi = [], [], []
        for n in sizes:
            m, dl, dh = asym_q([r["roundtrip_err"] for r in records if r["n"] == n and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axC.errorbar(sizes, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axC.set_xscale("log", base=2); axC.set_yscale("log")
    axC.set_xticks(sizes); axC.set_xticklabels([str(s) for s in sizes])
    axC.set_title("C. Round-Trip DCT-II + IDCT-III Relative Error")
    axC.set_xlabel("Signal Length N"); axC.set_ylabel("Relative L2 Error (log)")

    # Panel D: cleanly separated labels with leader lines
    offsets = {
        "SciPy PocketFFT": (16, -24),
        "Makhoul N-FFT": (22, 18),
        "Lee (1984) Radix-2": (-95, -24),
        "Direct O(N²) Matrix": (-120, -18),
    }
    for name in names:
        sub = [r for r in records if r["n"] == 1024 and r["solver"] == name]
        xs = [r["time_ms"] for r in sub]
        ys = [r["roundtrip_err"] for r in sub]
        axD.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], s=48, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[name]
        axD.annotate(
            name, (mx, my), xytext=(dx, dy), textcoords="offset points",
            color=COLORS[name], fontweight="bold", fontsize=8.5,
            arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8, alpha=0.7),
        )
    axD.set_xscale("log"); axD.set_yscale("log")
    axD.margins(x=0.25, y=0.45)
    axD.set_title("D. Speed vs Accuracy Pareto (N = 1024)")
    axD.set_xlabel("Wall Time (ms, log)"); axD.set_ylabel("Round-Trip Error (log)")

    handles, labels = axA.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("Discrete Cosine Transform (DCT-II) Four-Engine Benchmark — Median [Q25, Q75] (5 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(out_path)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
