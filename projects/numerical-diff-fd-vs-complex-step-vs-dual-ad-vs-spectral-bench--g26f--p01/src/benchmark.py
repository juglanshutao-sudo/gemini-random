"""Run the Numerical & Automatic Differentiation benchmark and generate metrics + plot."""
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
    chebyshev_spectral_deriv_max_err,
    complex_step,
    dual_ad,
    fd_central,
    fd_forward,
)


def _time_us(fn, loops: int = 2000, repeats: int = 7) -> Dict[str, float]:
    # Warmup
    for _ in range(200):
        fn()
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        for _ in range(loops):
            fn()
        dt = (time.perf_counter() - t0) * 1e6 / loops
        samples.append(dt)
    samples.sort()
    q1 = float(np.percentile(samples, 25))
    q3 = float(np.percentile(samples, 75))
    return {
        "median_us": round(float(statistics.median(samples)), 4),
        "iqr_us": round(q3 - q1, 4),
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
        d_err = max(abs(d_val - exact) / denom, 1e-17)
        for h in h_values:
            e_fwd = max(abs(fd_forward(spec["real"], x0, h) - exact) / denom, 1e-17)
            e_cen = max(abs(fd_central(spec["real"], x0, h) - exact) / denom, 1e-17)
            e_cs = max(abs(complex_step(spec["complex"], x0, h) - exact) / denom, 1e-17)
            errs["fd_forward"].append(e_fwd)
            errs["fd_central"].append(e_cen)
            errs["complex_step"].append(e_cs)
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
            max(chebyshev_spectral_deriv_max_err(spec["real"], spec["exact"], n, spec["domain"]), 1e-17)
            for n in n_values
        ]

    # Latency benchmark on Squire-Trapp f1
    sp = TEST_FUNCTIONS["squire_trapp"]
    x0 = sp["x0"]
    timings = {
        "fd_forward": _time_us(lambda: fd_forward(sp["real"], x0, 1e-8)),
        "fd_central": _time_us(lambda: fd_central(sp["real"], x0, 1e-5)),
        "complex_step": _time_us(lambda: complex_step(sp["complex"], x0, 1e-20)),
        "dual_ad": _time_us(lambda: dual_ad(sp["dual"], x0)),
        "chebyshev_N24": _time_us(
            lambda: chebyshev_spectral_deriv_max_err(sp["real"], sp["exact"], 24, sp["domain"]),
            loops=200,
            repeats=7,
        ),
    }

    metrics = {
        "h_values": h_values,
        "n_values": n_values,
        "step_sweep": step_sweep,
        "summary_best": summary_best,
        "spectral_sweep": spectral_sweep,
        "timings_us": timings,
    }

    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # Plot 2-panel figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    st = step_sweep["squire_trapp"]
    ax1.loglog(h_values, st["fd_forward"], "o-", color="#d9534f", lw=2.0, ms=4.5, label="FD Forward O(h)")
    ax1.loglog(h_values, st["fd_central"], "s-", color="#f0ad4e", lw=2.0, ms=4.5, label="FD Central O(h²)")
    ax1.loglog(h_values, st["complex_step"], "^-", color="#0275d8", lw=2.2, ms=5.0, label="Complex-Step (Squire-Trapp)")
    ax1.loglog(h_values, st["dual_ad"], "--", color="#5cb85c", lw=2.2, label="Dual-Number AD (exact)")
    ax1.axhline(2.22e-16, color="#888888", ls=":", lw=1.1, label="IEEE-754 float64 ε")
    ax1.invert_xaxis()
    ax1.set_title("A. Step-Size Sensitivity on exp(x)/√(sin³x+cos³x) at x=0.5", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Step size h (decreasing →)", fontsize=10)
    ax1.set_ylabel("Relative error |d_num - d_exact| / |d_exact|", fontsize=10)
    ax1.set_ylim(5e-18, 2.0)
    ax1.grid(True, which="both", alpha=0.25)
    ax1.legend(fontsize=8.5, loc="lower left", framealpha=0.92)

    colors = {"squire_trapp": "#0275d8", "gaussian_osc": "#9b59b6", "log_cosine": "#16a085"}
    for fname, spec in TEST_FUNCTIONS.items():
        ax2.semilogy(n_values, spectral_sweep[fname], "o-", lw=2.0, ms=5, color=colors[fname], label=spec["label"])
    ax2.axhline(2.22e-16, color="#888888", ls=":", lw=1.1, label="float64 ε")
    ax2.set_title("B. Chebyshev Spectral Differentiation Convergence vs Nodes N", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Chebyshev-Lobatto polynomial degree N", fontsize=10)
    ax2.set_ylabel("Max nodal relative error on domain", fontsize=10)
    ax2.set_ylim(5e-18, 10.0)
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8.5, loc="upper right", framealpha=0.92)

    fig.suptitle("Numerical vs Algorithmic vs Spectral Differentiation Accuracy", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["summary_best"], indent=2))
