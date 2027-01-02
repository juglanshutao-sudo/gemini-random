"""V2 Benchmark: Numerical vs Complex-Step vs Dual AD vs Chebyshev Spectral Differentiation."""
from __future__ import annotations
import json
import pathlib
import statistics
import time
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .methods import (
    TEST_FUNCTIONS,
    chebyshev_diff_matrix,
    chebyshev_spectral_deriv_max_err,
    complex_step,
    dual_ad,
    fd_central,
    fd_forward,
)


def _time_us(fn, loops: int = 2000, repeats: int = 9) -> Dict[str, float]:
    for _ in range(250):
        fn()
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        for _ in range(loops):
            fn()
        samples.append((time.perf_counter() - t0) * 1e6 / loops)
    q1, q3 = float(np.percentile(samples, 25)), float(np.percentile(samples, 75))
    return {
        "median_us": round(float(statistics.median(samples)), 4),
        "iqr_us": round(q3 - q1, 4),
        "repeats": repeats,
        "loops": loops,
    }


def run_benchmark(out_dir: pathlib.Path) -> Dict:
    h_values = [10.0 ** (-k) for k in range(1, 17)]
    n_values = [6, 8, 12, 16, 20, 24, 32, 40, 48]

    step_sweep: Dict[str, Dict[str, List[float]]] = {}
    summary_best: Dict[str, Dict[str, float]] = {}

    for fname, spec in TEST_FUNCTIONS.items():
        x0 = spec["x0"]
        exact = spec["exact"](x0)
        denom = max(abs(exact), 1e-15)
        errs = {"fd_forward": [], "fd_central": [], "complex_step": [], "dual_ad": []}
        d_val = dual_ad(spec["dual"], x0)
        d_err = abs(d_val - exact) / denom
        for h in h_values:
            errs["fd_forward"].append(abs(fd_forward(spec["real"], x0, h) - exact) / denom)
            errs["fd_central"].append(abs(fd_central(spec["real"], x0, h) - exact) / denom)
            errs["complex_step"].append(abs(complex_step(spec["complex"], x0, h) - exact) / denom)
            errs["dual_ad"].append(d_err)
        step_sweep[fname] = errs
        summary_best[fname] = {
            "exact_value": exact,
            "fd_forward_min_rel_err": min(errs["fd_forward"]),
            "fd_central_min_rel_err": min(errs["fd_central"]),
            "complex_step_min_rel_err": min(errs["complex_step"]),
            "dual_ad_rel_err": d_err,
        }

    spectral_sweep: Dict[str, List[float]] = {}
    for fname, spec in TEST_FUNCTIONS.items():
        spectral_sweep[fname] = [
            chebyshev_spectral_deriv_max_err(spec["real"], spec["exact"], n, spec["domain"])
            for n in n_values
        ]

    # Fair timing: single-point scalar methods + precomputed Chebyshev matvec per node (no oracle f_exact!)
    sp = TEST_FUNCTIONS["squire_trapp"]
    x0 = sp["x0"]
    a, b = sp["domain"]
    xi, D24 = chebyshev_diff_matrix(24)
    x_nodes = 0.5 * (b - a) * xi + 0.5 * (a + b)
    vals24 = np.array([sp["real"](float(xv)) for xv in x_nodes], dtype=np.float64)
    scale = 2.0 / (b - a)

    timings = {
        "fd_forward": _time_us(lambda: fd_forward(sp["real"], x0, 1e-8)),
        "fd_central": _time_us(lambda: fd_central(sp["real"], x0, 1e-5)),
        "complex_step": _time_us(lambda: complex_step(sp["complex"], x0, 1e-20)),
        "dual_ad": _time_us(lambda: dual_ad(sp["dual"], x0)),
        "chebyshev_D24_matvec": _time_us(lambda: scale * (D24 @ vals24), loops=2000, repeats=9),
    }

    metrics = {
        "h_values": h_values,
        "n_values": n_values,
        "step_sweep": step_sweep,
        "summary_best": summary_best,
        "spectral_sweep": spectral_sweep,
        "timings_us": timings,
        "error_norm": "global_linf_relative",
        "plot_floor_clamp": 1e-17,
    }

    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # 3-panel publication figure (fixes clipping, legend overlap, floor disclosure, and plots latency+IQR)
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    floor = 1e-17
    clamp = lambda arr: [max(v, floor) for v in arr]

    st = step_sweep["squire_trapp"]
    ax1.loglog(h_values, clamp(st["fd_forward"]), "o-", color="#d9534f", lw=2.0, ms=4.5, label="FD Forward O(h)")
    ax1.loglog(h_values, clamp(st["fd_central"]), "s--", color="#f0ad4e", lw=2.2, ms=5.5, mfc="none", label="FD Central O(h²)")
    ax1.loglog(h_values, clamp(st["complex_step"]), "^-", color="#0275d8", lw=2.0, ms=4.5, label="Complex-Step")
    ax1.loglog(h_values, clamp(st["dual_ad"]), ":", color="#2ca02c", lw=2.5, label="Dual AD (exact, clamped 1e-17)")
    ax1.axhline(2.22e-16, color="#888888", ls=":", lw=1.1, label="float64 ε (2.22e-16)")
    ax1.invert_xaxis()
    ax1.set_title("A. Step-Size Sensitivity (Squire-Trapp)", fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("Step size h (decreasing →)", fontsize=9.5)
    ax1.set_ylabel("Relative error (0 clamped to 1e-17)", fontsize=9.5)
    ax1.set_ylim(5e-18, 5.0)
    ax1.grid(True, which="both", alpha=0.25)
    ax1.legend(fontsize=7.8, loc="upper right", framealpha=0.92)

    colors = {"squire_trapp": "#0275d8", "gaussian_osc": "#9b59b6", "log_cosine": "#16a085"}
    for fname, spec in TEST_FUNCTIONS.items():
        ax2.semilogy(n_values, clamp(spectral_sweep[fname]), "o-", lw=2.0, ms=5, color=colors[fname], label=spec["label"])
    ax2.axhline(2.22e-16, color="#888888", ls=":", lw=1.1, label="float64 ε")
    ax2.set_title("B. Chebyshev Spectral L∞ Rel. Error", fontsize=10.5, fontweight="bold")
    ax2.set_xlabel("Polynomial degree N (N+1 nodes)", fontsize=9.5)
    ax2.set_ylabel("||d_num - d_true||∞ / ||d_true||∞", fontsize=9.5)
    ax2.set_ylim(5e-18, 40.0)
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8.0, loc="lower left", framealpha=0.92)

    t_keys = ["fd_forward", "fd_central", "complex_step", "dual_ad", "chebyshev_D24_matvec"]
    t_labels = ["FD Fwd", "FD Cen", "Complex\nStep", "Dual AD\n(Python)", "Cheb D24\n(25 pts)"]
    meds = [timings[k]["median_us"] for k in t_keys]
    iqrs = [timings[k]["iqr_us"] for k in t_keys]
    bar_colors = ["#d9534f", "#f0ad4e", "#0275d8", "#2ca02c", "#16a085"]
    x_pos = np.arange(len(t_keys))
    ax3.bar(x_pos, meds, yerr=iqrs, capsize=4, color=bar_colors, alpha=0.88)
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels(t_labels, fontsize=8.5)
    ax3.set_ylabel("Median latency (µs, errorbar = IQR)", fontsize=9.5)
    ax3.set_title("C. Execution Latency (9 repeats × 2000)", fontsize=10.5, fontweight="bold")
    ax3.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Numerical vs Complex-Step vs Dual AD vs Chebyshev Spectral Differentiation", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["spectral_sweep"]["log_cosine"], indent=2))
