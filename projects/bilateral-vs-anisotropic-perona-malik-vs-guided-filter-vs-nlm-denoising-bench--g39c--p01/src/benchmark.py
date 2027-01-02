"""Single-threaded V2 benchmark for P01 Edge-Preserving Denoising."""
from __future__ import annotations
import gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter, NullFormatter

from edge_filters import (
    make_phantom, psnr, edge_preservation_index,
    bilateral_filter, perona_malik_diffusion, guided_filter, nlm_filter,
)

METHODS = [
    ("Bilateral Filter", "#1f77b4", "o", lambda x, sg: bilateral_filter(x, 3, 2.0, max(0.08, 2.2 * sg))),
    ("Perona-Malik", "#ff7f0e", "s", lambda x, sg: perona_malik_diffusion(x, 12, max(0.06, 1.4 * sg), 0.2)),
    ("Guided Filter", "#2ca02c", "^", lambda x, sg: guided_filter(x, 3, max(0.004, 1.5 * sg * sg))),
    ("Non-Local Means", "#d62728", "D", lambda x, sg: nlm_filter(x, 4, 1, max(0.06, 1.3 * sg))),
]


def _timed_run(fn, noisy: np.ndarray, sg: float):
    """Run with warmup and adaptive repeat count so sub-ms filters have low jitter."""
    out = fn(noisy, sg)
    gc.collect()
    gc.disable()
    try:
        # Calibrate repeats to span >= 4 ms
        t0 = time.perf_counter()
        out = fn(noisy, sg)
        dt = time.perf_counter() - t0
        reps = max(3, min(40, int(0.006 / max(dt, 1e-6))))
        t1 = time.perf_counter()
        for _ in range(reps):
            out = fn(noisy, sg)
        elapsed_ms = (time.perf_counter() - t1) * 1000.0 / reps
    finally:
        gc.enable()
    return out, elapsed_ms


def run_benchmark() -> dict:
    seeds = [0, 1, 2, 3, 4]
    records = []

    # Sweep 1: Noise sigma (n=64)
    for sg in [0.04, 0.08, 0.12, 0.18]:
        for seed in seeds:
            clean = make_phantom(64, seed=seed)
            rng = np.random.default_rng(1000 + seed * 17 + int(sg * 1000))
            noisy = np.clip(clean + rng.normal(0.0, sg, clean.shape), 0.0, 1.0)
            for name, _, _, fn in METHODS:
                recon, ms = _timed_run(fn, noisy, sg)
                records.append({
                    "sweep": "noise", "param": sg, "seed": seed, "method": name,
                    "psnr": psnr(clean, recon), "epi": edge_preservation_index(clean, recon), "time_ms": ms,
                })

    # Sweep 2: Image size N (sigma=0.10)
    for n in [32, 64, 96, 128]:
        for seed in seeds:
            clean = make_phantom(n, seed=seed)
            rng = np.random.default_rng(2000 + seed * 31 + n)
            sg = 0.10
            noisy = np.clip(clean + rng.normal(0.0, sg, clean.shape), 0.0, 1.0)
            for name, _, _, fn in METHODS:
                recon, ms = _timed_run(fn, noisy, sg)
                records.append({
                    "sweep": "size", "param": n, "seed": seed, "method": name,
                    "psnr": psnr(clean, recon), "epi": edge_preservation_index(clean, recon), "time_ms": ms,
                })

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "data").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    payload = {"meta": {"seeds": seeds, "threads": os.environ.get("OPENBLAS_NUM_THREADS", "1")}, "records": records}
    (out_dir / "data/benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(records, out_dir / "assets/benchmark.png")
    return payload


def _agg(records, sweep, method, metric):
    params = sorted({r["param"] for r in records if r["sweep"] == sweep})
    med, lo, hi = [], [], []
    for p in params:
        vals = [r[metric] for r in records if r["sweep"] == sweep and r["method"] == method and r["param"] == p]
        q25, q50, q75 = np.percentile(vals, [25, 50, 75])
        med.append(q50); lo.append(q50 - q25); hi.append(q75 - q50)
    return params, np.array(med), np.array([lo, hi])


def plot_results(records, out_path: Path):
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.6), dpi=160)
    fig.suptitle("Edge-Preserving Denoising: Bilateral vs Perona-Malik vs Guided Filter vs NLM (V2, Median [Q25, Q75], 5 Seeds)", fontsize=11, fontweight="bold")

    # Panel A: PSNR vs noise sigma
    ax = axes[0, 0]
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "noise", name, "psnr")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("A. Reconstruction PSNR vs Gaussian Noise (N=64)")
    ax.set_xlabel("Noise Std (sigma)")
    ax.set_ylabel("PSNR (dB, higher is better)")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    # Panel B: EPI vs noise sigma
    ax = axes[0, 1]
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "noise", name, "epi")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("B. Edge Preservation Index (EPI) vs Noise (N=64)")
    ax.set_xlabel("Noise Std (sigma)")
    ax.set_ylabel("Gradient Correlation EPI (higher is better)")
    ax.grid(alpha=0.25)

    # Panel C: Runtime vs image size N (log scale with explicit clean ScalarFormatter ticks)
    ax = axes[1, 0]
    all_t = []
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "size", name, "time_ms")
        all_t.extend(y.tolist())
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log")
    lo_t, hi_t = min(all_t) * 0.7, max(all_t) * 1.4
    ax.set_ylim(lo_t, hi_t)
    cand_ticks = [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100]
    vis_ticks = [t for t in cand_ticks if lo_t <= t <= hi_t]
    if len(vis_ticks) >= 3:
        ax.set_yticks(vis_ticks)
        fmt = ScalarFormatter()
        fmt.set_scientific(False)
        ax.yaxis.set_major_formatter(fmt)
        ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title("C. Runtime Scaling vs Image Size N (sigma=0.10)")
    ax.set_xlabel("Image Side Length N (pixels)")
    ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both")

    # Panel D: Pareto PSNR vs Runtime at N=96, sigma=0.10
    ax = axes[1, 1]
    offsets = {
        "Guided Filter": (12, -16),
        "Perona-Malik": (12, 10),
        "Bilateral Filter": (-92, -18),
        "Non-Local Means": (-108, 10),
    }
    for name, col, mk, _ in METHODS:
        sub = [r for r in records if r["sweep"] == "size" and r["param"] == 96 and r["method"] == name]
        ts = [r["time_ms"] for r in sub]
        ps = [r["psnr"] for r in sub]
        ax.scatter(ts, ps, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(ts)), float(np.median(ps))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points",
                    fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.margins(x=0.25, y=0.20)
    ax.set_title("D. Quality-Speed Pareto Frontier (N=96, sigma=0.10)")
    ax.set_xlabel("Runtime (ms, log scale)")
    ax.set_ylabel("PSNR (dB)")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
