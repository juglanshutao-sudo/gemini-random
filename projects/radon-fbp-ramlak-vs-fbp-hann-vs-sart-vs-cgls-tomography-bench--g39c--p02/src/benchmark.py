"""Single-threaded V2 benchmark for P02 Radon Tomography Reconstruction."""
from __future__ import annotations
import gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from tomography import (
    radon_matrix, radon_forward_oversampled,
    fbp_reconstruct, sart_reconstruct, cgls_reconstruct, nrmse,
)

METHODS = [
    ("FBP (Ram-Lak)", "#1f77b4", "o"),
    ("FBP (Hann)", "#ff7f0e", "s"),
    ("SART", "#2ca02c", "^"),
    ("CGLS (Tikhonov)", "#d62728", "D"),
]


def _run_method(name: str, A: np.ndarray, sino: np.ndarray, angles: np.ndarray, n: int):
    # Note: CGLS uses fixed non-oracle lam=0.5 across all noise levels (R1 P0 fix)
    def _call():
        if name == "FBP (Ram-Lak)":
            return fbp_reconstruct(sino, angles, "ram-lak")
        if name == "FBP (Hann)":
            return fbp_reconstruct(sino, angles, "hann")
        if name == "SART":
            return sart_reconstruct(A, sino, n, n_iter=25, omega=0.8)
        return cgls_reconstruct(A, sino, n, n_iter=20, lam=0.5)

    _ = _call()
    gc.collect()
    gc.disable()
    try:
        t0 = time.perf_counter()
        out = _call()
        dt = time.perf_counter() - t0
        reps = max(2, min(15, int(0.008 / max(dt, 1e-6))))
        t1 = time.perf_counter()
        for _ in range(reps):
            out = _call()
        ms = (time.perf_counter() - t1) * 1000.0 / reps
    finally:
        gc.enable()
    return out, ms


def run_benchmark() -> dict:
    seeds = [0, 1, 2, 3, 4]
    n = 32
    records = []

    # Sweep 1: Sparse-view angles (noise=0.05)
    for n_ang in [12, 20, 32, 48]:
        A, _ = radon_matrix(n, n_ang)
        for seed in seeds:
            clean, sino0, angles = radon_forward_oversampled(n, n_ang, seed=seed, oversample=2)
            rng = np.random.default_rng(3000 + seed * 19 + n_ang)
            sino = sino0 + rng.normal(0.0, 0.05 * np.std(sino0), sino0.shape)
            for name, _, _ in METHODS:
                recon, ms = _run_method(name, A, sino, angles, n)
                records.append({
                    "sweep": "angles", "param": n_ang, "seed": seed, "method": name,
                    "nrmse": nrmse(clean, recon), "time_ms": ms,
                })

    # Sweep 2: Sinogram noise level (n_angles=32, non-oracle regularization)
    A32, _ = radon_matrix(n, 32)
    for rel_sg in [0.01, 0.05, 0.12, 0.22]:
        for seed in seeds:
            clean, sino0, angles = radon_forward_oversampled(n, 32, seed=seed, oversample=2)
            rng = np.random.default_rng(4000 + seed * 23 + int(rel_sg * 1000))
            sino = sino0 + rng.normal(0.0, rel_sg * np.std(sino0), sino0.shape)
            for name, _, _ in METHODS:
                recon, ms = _run_method(name, A32, sino, angles, n)
                records.append({
                    "sweep": "noise", "param": rel_sg, "seed": seed, "method": name,
                    "nrmse": nrmse(clean, recon), "time_ms": ms,
                })

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "data").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    payload = {"meta": {"seeds": seeds, "n": n, "oversample": 2, "threads": os.environ.get("OPENBLAS_NUM_THREADS", "1")}, "records": records}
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
    fig.suptitle("Radon Tomography: FBP (Ram-Lak / Hann) vs SART vs CGLS (V2 Non-Inverse-Crime, Median [Q25, Q75], 5 Seeds)", fontsize=10.5, fontweight="bold")

    ax = axes[0, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "angles", name, "nrmse")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("A. Sparse-View NRMSE vs Projection Angles (5% Noise)")
    ax.set_xlabel("Number of Projection Angles")
    ax.set_ylabel("NRMSE (lower is better)")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "noise", name, "nrmse")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("B. Noise Robustness (32 Angles, Fixed Non-Oracle lam=0.5)")
    ax.set_xlabel("Relative Sinogram Noise Std")
    ax.set_ylabel("NRMSE (lower is better)")
    ax.grid(alpha=0.25)

    ax = axes[1, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "angles", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("C. Reconstruction Runtime vs Projection Angles")
    ax.set_xlabel("Number of Projection Angles")
    ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both")

    # Panel D: Pareto NRMSE vs Runtime at 32 angles, 5% noise — fixed R3 label offsets!
    ax = axes[1, 1]
    offsets = {
        "FBP (Ram-Lak)": (14, 14),
        "FBP (Hann)": (14, -18),
        "CGLS (Tikhonov)": (-110, -18),
        "SART": (-72, 16),
    }
    # Check actual vertical order of Ram-Lak vs Hann dynamically so leaders NEVER cross
    sub_rl = [r["nrmse"] for r in records if r["sweep"] == "angles" and r["param"] == 32 and r["method"] == "FBP (Ram-Lak)"]
    sub_hn = [r["nrmse"] for r in records if r["sweep"] == "angles" and r["param"] == 32 and r["method"] == "FBP (Hann)"]
    if np.median(sub_rl) < np.median(sub_hn):
        offsets["FBP (Ram-Lak)"] = (14, -18)
        offsets["FBP (Hann)"] = (14, 16)
    else:
        offsets["FBP (Ram-Lak)"] = (14, 16)
        offsets["FBP (Hann)"] = (14, -18)

    for name, col, mk in METHODS:
        sub = [r for r in records if r["sweep"] == "angles" and r["param"] == 32 and r["method"] == name]
        ts = [r["time_ms"] for r in sub]
        es = [r["nrmse"] for r in sub]
        ax.scatter(ts, es, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(ts)), float(np.median(es))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points",
                    fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.margins(x=0.25, y=0.22)
    ax.set_title("D. Accuracy-Speed Pareto (32 Angles, 5% Noise)")
    ax.set_xlabel("Runtime (ms, log scale)")
    ax.set_ylabel("NRMSE (lower is better)")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
