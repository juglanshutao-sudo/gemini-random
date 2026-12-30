"""Run P01 Quadrature benchmark and generate 3-panel convergence & work-precision chart."""
from __future__ import annotations
import json
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from quadrature import composite_simpson, gauss_legendre, clenshaw_curtis, tanh_sinh, get_benchmarks

RESULTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    benchmarks = get_benchmarks()
    methods = [
        ("Simpson", composite_simpson),
        ("Gauss-Legendre", gauss_legendre),
        ("Clenshaw-Curtis", clenshaw_curtis),
        ("Tanh-Sinh (DE)", tanh_sinh),
    ]
    ns = [9, 17, 33, 65, 129, 257]
    repeats = 15

    records = []
    for bname, (fn, a, b, exact, _label) in benchmarks.items():
        for mname, mfn in methods:
            for n in ns:
                # Warmup
                val = mfn(fn, a, b, n)
                times_ms = []
                for _ in range(repeats):
                    t0 = time.perf_counter()
                    val = mfn(fn, a, b, n)
                    times_ms.append((time.perf_counter() - t0) * 1000.0)
                err = abs(val - exact)
                records.append({
                    "benchmark": bname,
                    "method": mname,
                    "n": n,
                    "estimate": val,
                    "exact": exact,
                    "abs_err": err,
                    "time_ms_median": float(np.median(times_ms)),
                    "time_ms_iqr": float(np.percentile(times_ms, 75) - np.percentile(times_ms, 25)),
                })

    (RESULTS_DIR / "quadrature_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    colors = {
        "Simpson": "#e63946",
        "Gauss-Legendre": "#1d3557",
        "Clenshaw-Curtis": "#2a9d8f",
        "Tanh-Sinh (DE)": "#f4a261",
    }
    markers = {"Simpson": "^", "Gauss-Legendre": "o", "Clenshaw-Curtis": "s", "Tanh-Sinh (DE)": "D"}

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.suptitle("Numerical Quadrature Lab: Simpson vs Gauss-Legendre vs Clenshaw-Curtis vs Tanh-Sinh (DE)", fontsize=13, fontweight="bold", y=0.98)

    for ax, (bname, (_fn, _a, _b, _exact, title)) in zip(axes, benchmarks.items()):
        for mname, _ in methods:
            sub = [r for r in records if r["benchmark"] == bname and r["method"] == mname]
            xs = [r["n"] for r in sub]
            ys = [max(r["abs_err"], 1e-16) for r in sub]
            ax.loglog(xs, ys, color=colors[mname], marker=markers[mname], lw=2.0, markersize=6.0, label=mname)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Quadrature Nodes n (log)")
        ax.set_ylabel("Absolute Error |I_n - I_exact| (log)")
        ax.set_ylim(5e-17, 2.0)
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(frameon=True, fontsize=8.5, loc="lower left")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "quadrature_benchmark.png", dpi=160)
    plt.close(fig)

    print("Saved P01 quadrature benchmark")
    for bname in benchmarks:
        print(f"--- {bname} (n=65) ---")
        for r in records:
            if r["benchmark"] == bname and r["n"] == 65:
                print(f"  {r['method']:16s} err={r['abs_err']:.3e} t={r['time_ms_median']:.3f}ms")


if __name__ == "__main__":
    main()
